import os
import argparse
import asyncio
import requests
from gtts import gTTS
from playwright.async_api import async_playwright
from moviepy.editor import AudioFileClip, ImageClip, concatenate_videoclips

# 1. 룰 기반 대본 자동 조합
def generate_rule_based_script(product_name, price, rating, hook_keyword):
    hook_text = f"매일 반복되는 {hook_keyword} 때문에 스트레스받으셨나요?"
    body_text = f"한 손에 쏙 들어오는 {product_name}! 평점 {rating}점으로 후기 검증 완료!"
    full_speech = f"{hook_text} {body_text} 댓글에서 쿠팡 최저가 구매 링크를 확인해보세요."
    return {
        "hook": hook_text,
        "body": body_text,
        "speech": full_speech
    }

# 2. 무료 음성 생성 (gTTS)
def generate_tts(text: str, output_audio: str = "narration.mp3"):
    print("[1/3] 무료 AI 음성(gTTS) 생성 중...")
    tts = gTTS(text=text, lang='ko')
    tts.save(output_audio)
    print(f"  └─ 음성 저장 완료: {output_audio}")
    return output_audio

# 3. 여러 상품 이미지 URL 다운로드
def download_images(image_urls_str):
    urls = [url.strip() for url in image_urls_str.split(",") if url.strip()]
    downloaded_paths = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    for idx, url in enumerate(urls):
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code == 200:
                img_path = f"img_{idx}.jpg"
                with open(img_path, "wb") as f:
                    f.write(resp.content)
                downloaded_paths.append(img_path)
        except Exception as e:
            print(f"이미지 다운로드 실패 ({url}): {e}")
    return downloaded_paths

# 4. HTML 캡처 및 다중 이미지 슬라이드 줌인 렌더링
async def render_html_to_shorts(html_template_path, data_dict, audio_path, image_urls_str, output_mp4="shorts_result.mp4"):
    print("[2/3] HTML 템플릿 바인딩 및 다중 이미지 세로 영상 렌더링 중...")
    
    img_paths = download_images(image_urls_str)
    if not img_paths:
        print("⚠️ 다운로드된 이미지가 없어 기본 플레이스홀더를 사용합니다.")
        img_paths = ["[suspicious link removed]"]

    captured_frames = []
    with open(html_template_path, "r", encoding="utf-8") as f:
        template_content = f.read()

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1080, "height": 1920})
        
        for idx, img_p in enumerate(img_paths):
            abs_img_p = os.path.abspath(img_p) if os.path.exists(img_p) else img_p
            rendered_html = template_content.replace("{HOOK_TEXT}", data_dict["hook"])\
                                            .replace("{PRICE}", data_dict["price"])\
                                            .replace("{RATING}", data_dict["rating"])\
                                            .replace("{BODY_TEXT}", data_dict["body"])\
                                            .replace("{IMAGE_PATH}", abs_img_p)

            temp_html_file = f"rendered_temp_{idx}.html"
            with open(temp_html_file, "w", encoding="utf-8") as f:
                f.write(rendered_html)

            await page.goto(f"file://{os.path.abspath(temp_html_file)}")
            await page.wait_for_timeout(2000)
            frame_path = f"shorts_frame_{idx}.png"
            await page.screenshot(path=frame_path)
            captured_frames.append(frame_path)
            
            if os.path.exists(temp_html_file):
                os.remove(temp_html_file)

        await browser.close()

    audio_clip = AudioFileClip(audio_path)
    total_duration = audio_clip.duration
    num_frames = len(captured_frames)
    per_frame_duration = total_duration / num_frames

    # 이미지별 줌인 모션 적용 후 결합
    clips = []
    for f_path in captured_frames:
        b_clip = ImageClip(f_path).set_duration(per_frame_duration)
        
        def make_zoom(get_frame, t, dur=per_frame_duration):
            img = get_frame(t)
            zoom_factor = 1 + (0.08 * (t / dur))
            from PIL import Image
            import numpy as np
            pil_img = Image.fromarray(img)
            w, h = pil_img.size
            nw, nh = int(w * zoom_factor), int(h * zoom_factor)
            resized = pil_img.resize((nw, nh), Image.Resampling.LANCZOS)
            left = (nw - w) // 2
            top = (nh - h) // 2
            cropped = resized.crop((left, top, left + w, top + h))
            return np.array(cropped)

        anim_clip = b_clip.fl(lambda gf, t: make_zoom(gf, t, per_frame_duration))
        clips.append(anim_clip)

    final_video = concatenate_videoclips(clips, method="compose")
    final_video = final_video.set_audio(audio_clip)

    final_video.write_videofile(output_mp4, fps=30, codec="libx264", audio_codec="aac")

    for fp in captured_frames:
        if os.path.exists(fp): os.remove(fp)
    for ip in img_paths:
        if os.path.exists(ip): os.remove(ip)

    print(f"  └─ 다중 슬라이드 줌인 숏츠 최종 렌더링 완료: {output_mp4}")

# 5. 유튜브 메타데이터 및 고정 댓글 텍스트 파일 생성
def generate_youtube_metadata(coupang_url: str, product_name: str):
    print("[3/3] 유튜브 메타데이터 및 고정 댓글 파일 작성...")
    ftc_notice = "이 포스팅은 쿠팡 파트너스 활동의 일환으로 이에 따른 일정액의 수수료를 제공받습니다."
    title = f"[추천] {product_name} 솔직 사용 후기! #쿠팡 #쇼핑쇼츠"
    pinned_comment = f"👉 {product_name} 상세 보기 & 쿠팡 최저가 구매 링크:\n{coupang_url}\n\n※ {ftc_notice}"
    
    content = f"=== 유튜브 제목 ===\n{title}\n\n=== 유튜브 고정 댓글 ===\n{pinned_comment}\n"
    
    with open("youtube_metadata.txt", "w", encoding="utf-8") as f:
        f.write(content)
    print("  └─ youtube_metadata.txt 저장 완료!")

async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="https://link.coupang.com/a/sample")
    parser.add_argument("--name", default="상품명")
    parser.add_argument("--price", default="0원")
    parser.add_argument("--rating", default="4.8")
    parser.add_argument("--hook_keyword", default="스트레스")
    parser.add_argument("--image_urls", default="")
    args = parser.parse_args()

    script = generate_rule_based_script(args.name, args.price, args.rating, args.hook_keyword)
    audio_file = generate_tts(script["speech"])

    data_for_html = {
        "hook": script["hook"],
        "body": script["body"],
        "price": args.price,
        "rating": args.rating
    }
    await render_html_to_shorts("shorts_template.html", data_for_html, audio_file, args.image_urls)
    generate_youtube_metadata(args.url, args.name)

if __name__ == "__main__":
    asyncio.run(main())
