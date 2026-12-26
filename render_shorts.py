import os
import asyncio
import edge_tts
from playwright.async_api import async_playwright
from moviepy.editor import VideoFileClip, AudioFileClip

# =====================================================================
# 1. 룰 기반 대본 자동 슬롯 템플릿 (LLM API 미사용)
# =====================================================================
def generate_rule_based_script(product_name, price, rating, hook_keyword):
    """
    사전 정의된 룰에 따라 2초 훅과 본문 대본을 결합합니다.
    """
    hook_text = f"매일 반복되는 {hook_keyword} 때문에 스트레스받으셨나요?"
    body_text = f"한 손에 쏙 들어오는 {product_name}! 평점 {rating}점으로 후기 검증 완료!"
    full_speech = f"{hook_text} {body_text} 댓글에서 쿠팡 최저가 구매 링크를 확인해보세요."
    
    return {
        "hook": hook_text,
        "body": body_text,
        "speech": full_speech
    }

# =====================================================================
# 2. 무료 edge-tts 음성 생성 (Microsoft Edge AI 음성)
# =====================================================================
async def generate_tts(text: str, output_audio: str = "narration.mp3"):
    print("[1/3] 무료 AI 음성(TTS) 생성 중...")
    # ko-KR-SunHiNeural: 자연스러운 여성 음성
    # ko-KR-InJoonNeural: 남성 음성
    communicate = edge_tts.Communicate(text, "ko-KR-SunHiNeural")
    await communicate.save(output_audio)
    print(f"  └─ 음성 저장 완료: {output_audio}")
    return output_audio

# =====================================================================
# 3. HTML 템플릿 캡처 & 파이썬 세로 영상 합성
# =====================================================================
async def render_html_to_shorts(html_template_path, data_dict, audio_path, output_mp4="shorts_result.mp4"):
    print("[2/3] HTML 템플릿 바인딩 및 세로 영상 렌더링 중...")

    # HTML 템플릿 읽기 및 데이터 바인딩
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

    # Playwright를 이용해 HTML을 1080x1920 해상도 이미지로 스크린샷 캡처
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1080, "height": 1920})
        await page.goto(f"file://{os.path.abspath(temp_html_file)}")
        screenshot_path = "shorts_frame.png"
        await page.screenshot(path=screenshot_path)
        await browser.close()

    # MoviePy로 이미지와 TTS 오디오를 합성하여 final MP4 생성
    audio_clip = AudioFileClip(audio_path)
    duration = audio_clip.duration

    from moviepy.editor import ImageClip
    video_clip = ImageClip(screenshot_path).set_duration(duration)
    final_clip = video_clip.set_audio(audio_clip)

    final_clip.write_videofile(
        output_mp4,
        fps=30,
        codec="libx264",
        audio_codec="aac"
    )
    
    # 임시 파일 정리
    if os.path.exists(temp_html_file): os.remove(temp_html_file)
    if os.path.exists(screenshot_path): os.remove(screenshot_path)

    print(f"  └─ 9:16 세로 숏츠 최종 렌더링 완료: {output_mp4}")
    return output_mp4

# =====================================================================
# 4. 유튜브 고정 댓글 & 필수 법적 고지 메타데이터 생성
# =====================================================================
def generate_youtube_metadata(coupang_url: str, product_name: str):
    print("\n[3/3] 유튜브 메타데이터 및 공정위 필수 고지 문구 작성...")
    
    # 쿠팡 파트너스 공식 명시 규정문구 (변경 금지) [1]
    ftc_notice = "이 포스팅은 쿠팡 파트너스 활동의 일환으로 이에 따른 일정액의 수수료를 제공받습니다."
    
    metadata = {
        "title": f"[추천] {product_name} 솔직 사용 후기! #쿠팡 #쇼핑쇼츠",
        "pinned_comment": (
            f"👉 {product_name} 상세 보기 & 쿠팡 최저가 구매 링크:\n"
            f"{coupang_url}\n\n"
            f"※ {ftc_notice}"
        )
    }
    return metadata

# =====================================================================
# 전체 파이프라인 실행 함수
# =====================================================================
async def main():
    # 예시 상품 데이터
    product = {
        "name": "알밤 충전식 손난로",
        "price": "25,900원",
        "rating": "4.8",
        "hook_keyword": "손 시림 쓰레기",
        "image_path": "[suspicious link removed]",
        "link": "[suspicious link removed]"
    }

    # 1. 룰 기반 대본 생성
    script = generate_rule_based_script(
        product["name"], product["price"], product["rating"], product["hook_keyword"]
    )

    # 2. 무료 TTS 오디오 생성
    audio_file = await generate_tts(script["speech"])

    # 3. HTML 렌더링 & MP4 비디오 저장
    data_for_html = {
        "hook": script["hook"],
        "body": script["body"],
        "price": product["price"],
        "rating": product["rating"],
        "image_path": product["image_path"]
    }
    await render_html_to_shorts("shorts_template.html", data_for_html, audio_file)

    # 4. 고정 댓글 메타데이터 생성
    meta = generate_youtube_metadata(product["link"], product["name"])

    print("\n================ [최종 유튜브 고정 댓글] ================")
    print(meta["pinned_comment"])

if __name__ == "__main__":
    asyncio.run(main())
