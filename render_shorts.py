import os
import argparse
import asyncio
import requests
from gtts import gTTS
from playwright.async_api import async_playwright
from moviepy.editor import AudioFileClip, ImageClip, concatenate_videoclips

def generate_rule_based_script(product_name, price, rating, hook_keyword):
    hook_text = f"매일 반복되는 {hook_keyword} 때문에 스트레스받으셨나요?"
    body_text = f"한 손에 쏙 들어오는 {product_name}! 평점 {rating}점으로 후기 검증 완료!"
    full_speech = f"{hook_text} {body_text} 댓글에서 쿠팡 최저가 구매 링크를 확인해보세요."
    return {
        "hook": hook_text,
        "body": body_text,
        "speech": full_speech
    }

def generate_tts(text: str, output_audio: str = "narration.mp3"):
    print("[1/3] 무료 AI 음성(gTTS) 생성 중...")
    tts = gTTS(text=text, lang='ko')
    tts.save(output_audio)
    print(f"  └─ 음성 저장 완료: {output_audio}")
    return output_audio

def download_image(url: str, save_path: str):
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        res = requests.get(url, headers=headers, timeout=10)
        if res.status_code == 200:
            with open(save_path, 'wb') as f:
                f.write(res.content)
            return True
    except Exception as e:
        print(f"이미지 다운로드 실패: {e}")
    return False

async def render_html_to_shorts(html_template_path, data_dict, audio_path, image_urls, output_mp4="shorts_result.mp4"):
    print("[2/3] HTML 템플릿 바인딩 및 다중 이미지 슬라이드쇼 렌더링 중...")
    
    with open(html_template_path, "r", encoding="utf-8") as f:
        template_content = f.read()

    url_list = [u.strip() for u in image_urls.split(",") if u.strip()]
    if not url_list:
        url_list = ["sample_image.png"]

    audio_clip = AudioFileClip(audio_path)
    total_duration = audio_clip.duration
    slide_duration = total_duration / len(url_list)

    rendered_clips = []

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1080, "height": 1920})

        for idx, img_url in enumerate(url_list):
            local_img = f"temp_img_{idx}.jpg"
            downloaded = download_image(img_url, local_img)
            img_src = os.path.abspath(local_img) if downloaded else img_url

            rendered_html = template_content.replace("{HOOK_TEXT}", data_dict["hook"])                                            .replace("{PRICE}", data_dict["price"])                                            .replace("{RATING}", data_dict["rating"])                                            .replace("{BODY_TEXT}", data_dict["body"])                                            .replace("{IMAGE_PATH}", img_src)

            temp_html_file = f"rendered_temp_{idx}.html"
            with open(temp_html_file, "w", encoding="utf-8") as f:
                f.write(rendered_html)

            await page.goto(f"file://{os.path.abspath(temp_html_file)}")
            await page.wait_for_timeout(2000)
            
            shot_path = f"shorts_frame_{idx}.png"
            await page.screenshot(path=shot_path)

            base_clip = ImageClip(shot_path).set_duration(slide_duration)
            
            def zoom_effect(get_frame, t, dur=slide_duration):
                img = get_frame(t)
                zoom_factor = 1 + (0.10 * (t / dur))
                from PIL import Image
                pil_img = Image.fromarray(img)
                w, h = pil_img.size
                nw, nh = int(w * zoom_factor), int(h * zoom_factor)
                resized_img = pil_img.resize((nw, nh), Image.Resampling.LANCZOS)
                left = (nw - w) // 2
                top = (nh - h) // 2
                cropped_img = resized_img.crop((left, top, left + w, top + h))
                import numpy as np
                return np.array(cropped_img)

            anim_clip = base_clip.fl(zoom_effect)
            rendered_clips.append(anim_clip)

            if os.path.exists(temp_html_file): os.remove(temp_html_file)
            if os.path.exists(local_img): os.remove(local_img)
            if os.path.exists(shot_path): os.remove(shot_path)

        await browser.close()

    final_video = concatenate_videoclips(rendered_clips, method="compose")
    final_video = final_video.set_audio(audio_clip)

    final_video.write_videofile(output_mp4, fps=30, codec="libx264", audio_codec="aac")
    print(f"  └─ 다중 슬라이드 숏츠 최종 완료: {output_mp4}")

def generate_youtube_metadata(coupang_url: str, product_name: str):
    print("[3/3] 유튜브 메타데이터 및 고정 댓글 파일 작성...")
    ftc_notice = "이 포스팅은 쿠팡 파트너스 활동의 일환으로 이에 따른 일정액의 수수료를 제공받습니다."
    title = f"[추천] {product_name} 솔직 사용 후기! #쿠팡 #쇼핑쇼츠"
    pinned_comment = f"👉 {product_name} 상세 보기 & 쿠팡 최저가 구매 링크:
{coupang_url}

※ {ftc_notice}"
    
    content = f"=== 유튜브 제목 ===
{title}

=== 유튜브 고정 댓글 ===
{pinned_comment}
"
    
    with open("youtube_metadata.txt", "w", encoding="utf-8") as f:
        f.write(content)
    print("  └─ youtube_metadata.txt 저장 완료!")

async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="")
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
