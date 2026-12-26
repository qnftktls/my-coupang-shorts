import os
import argparse
import asyncio
from gtts import gTTS
from playwright.async_api import async_playwright
from moviepy.editor import AudioFileClip, ImageClip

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

async def render_html_to_shorts(html_template_path, data_dict, audio_path, output_mp4="shorts_result.mp4"):
    print("[2/3] HTML 템플릿 바인딩 및 세로 영상 렌더링 중...")
    with open(html_template_path, "r", encoding="utf-8") as f:
        template_content = f.read()

    rendered_html = template_content.replace("{HOOK_TEXT}", data_dict["hook"])\
                                    .replace("{PRICE}", data_dict["price"])\
                                    .replace("{RATING}", data_dict["rating"])\
                                    .replace("{BODY_TEXT}", data_dict["body"])\
                                    .replace("{IMAGE_PATH}", data_dict["image_path"])

    temp_html_file = "rendered_temp.html"
    with open(temp_html_file, "w", encoding="utf-8") as f:
        f.write(rendered_html)

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1080, "height": 1920})
        await page.goto(f"file://{os.path.abspath(temp_html_file)}")
        # 폰트 및 웹 이미지 로딩 대기 (3초)
        await page.wait_for_timeout(3000)
        screenshot_path = "shorts_frame.png"
        await page.screenshot(path=screenshot_path)
        await browser.close()

    audio_clip = AudioFileClip(audio_path)
    duration = audio_clip.duration

    video_clip = ImageClip(screenshot_path).set_duration(duration)
    final_clip = video_clip.set_audio(audio_clip)

    final_clip.write_videofile(output_mp4, fps=30, codec="libx264", audio_codec="aac")
    
    if os.path.exists(temp_html_file): os.remove(temp_html_file)
    if os.path.exists(screenshot_path): os.remove(screenshot_path)
    print(f"  └─ 9:16 세로 숏츠 최종 렌더링 완료: {output_mp4}")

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
    parser.add_argument("--image_url", default="[suspicious link removed]")
    args = parser.parse_args()

    script = generate_rule_based_script(args.name, args.price, args.rating, args.hook_keyword)
    audio_file = generate_tts(script["speech"])

    data_for_html = {
        "hook": script["hook"],
        "body": script["body"],
        "price": args.price,
        "rating": args.rating,
        "image_path": args.image_url
    }
    await render_html_to_shorts("shorts_template.html", data_for_html, audio_file)
    generate_youtube_metadata(args.url, args.name)

if __name__ == "__main__":
    asyncio.run(main())
