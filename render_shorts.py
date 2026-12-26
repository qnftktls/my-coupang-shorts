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
    
    # ... (HTML 읽기 및 Playwright 스크린샷 캡처 부분은 기존과 동일) ...
    
    audio_clip = AudioFileClip(audio_path)
    duration = audio_clip.duration

    # 1. 캡처한 1080x1920 화면 이미지 로드
    base_clip = ImageClip(screenshot_path).set_duration(duration)

    # 2. 크레딧 0원! 천천히 줌인(Ken Burns) 모션 효과 적용
    # 재생 시간(t) 동안 이미지가 1.0배에서 최대 1.12배까지 부드럽게 확대됩니다.
    def zoom_effect(get_frame, t):
        img = get_frame(t)
        # 시간의 흐름에 따라 12% 확대
        zoom_factor = 1 + (0.12 * (t / duration))
        
        from PIL import Image
        pil_img = Image.fromarray(img)
        w, h = pil_img.size
        new_w, new_h = int(w * zoom_factor), int(h * zoom_factor)
        
        # 중앙 기준으로 크기 확대 후 1080x1920으로 크롭
        resized_img = pil_img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        left = (new_w - w) // 2
        top = (new_h - h) // 2
        cropped_img = resized_img.crop((left, top, left + w, top + h))
        
        import numpy as np
        return np.array(cropped_img)

    # 3. 모션 효과 및 오디오 결합 후 렌더링
    animated_clip = base_clip.fl(zoom_effect)
    final_clip = animated_clip.set_audio(audio_clip)

    final_clip.write_videofile(
        output_mp4,
        fps=30,
        codec="libx264",
        audio_codec="aac"
    )
    
    print(f"  └─ 줌인 모션 적용 세로 숏츠 완료: {output_mp4}")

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
