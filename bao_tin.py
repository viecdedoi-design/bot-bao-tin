import asyncio
import html
import json
import os
import random
import re
import textwrap
import urllib.parse
import edge_tts
import feedparser
import requests
from moviepy import AudioClip, AudioFileClip, CompositeVideoClip, ImageClip, VideoFileClip, vfx
from PIL import Image, ImageDraw, ImageFont

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("CHAT_ID", "").strip()
PEXELS_API_KEY = os.environ.get("PEXELS_API_KEY", "").strip()

FILE_LICH_SU = "da_gui.json"
GIONG_DOC = "vi-VN-NamMinhNeural"

# Kho sáng tác dạng Tuổi & Câu thâm thúy (người xem tự đọc)
KHO_TUOI = [
    {
        "nhan": "TUỔI CANH NGỌ",
        "bieu_tuong": "🐴",
        "mau_nen": (26, 20, 38),
        "mau_nhan": (255, 196, 54),
        "dong_chu": [
            "Bề ngoài phóng khoáng, hay cười cho qua,",
            "Nhưng trong lòng gánh đủ chuyện không nói ra.",
            "Càng va vấp càng cứng cáp, không chịu khuất phục trước sóng gió.",
            "Các bạn thấy thế nào?",
        ],
    },
    {
        "nhan": "TUỔI ẤT HỢI",
        "bieu_tuong": "🐷",
        "mau_nen": (18, 32, 38),
        "mau_nhan": (74, 222, 128),
        "dong_chu": [
            "Hiền lành không có nghĩa là dễ bắt nạt,",
            "Chỉ là chọn im lặng để giữ bình yên cho mình.",
            "Ai chân thành sẽ giữ trọn, ai giả tạo tự khắc rời xa.",
            "Các bạn thấy thế nào?",
        ],
    },
    {
        "nhan": "TUỔI ĐINH MÃO",
        "bieu_tuong": "🐇",
        "mau_nen": (36, 20, 28),
        "mau_nhan": (251, 113, 133),
        "dong_chu": [
            "Nhìn nhẹ nhàng vậy thôi nhưng tâm tư sâu lắm,",
            "Chuyện gì cũng để bụng, ít khi than thở nửa lời.",
            "Thời tới thì bước chân nào cũng vững vàng.",
            "Các bạn thấy thế nào?",
        ],
    },
    {
        "nhan": "TUỔI BÍNH DẦN",
        "bieu_tuong": "🐯",
        "mau_nen": (34, 24, 16),
        "mau_nhan": (251, 146, 60),
        "dong_chu": [
            "Sống thẳng thắn, bộc trực, ghét vòng vo,",
            "Đôi khi mất lòng vì nói thật nhưng chưa từng hại ai.",
            "Càng về sau càng tự lập, tự mở đường cho chính mình.",
            "Các bạn thấy thế nào?",
        ],
    },
]

# Kho sáng tác tự do: khám phá lạ, chiêm nghiệm đời sống, góc nhìn dí dỏm
KHO_SANG_TAC = [
    {
        "chu_de": "CHUYỆN LẠ & KHÁM PHÁ",
        "tieu_de": "Đố bạn vì sao có những thứ quen mắt mà đa số vẫn hiểu nhầm?",
        "loi_doc": (
            "Đố bạn biết vì sao nhiều thứ nhìn quen mắt mỗi ngày nhưng khi hỏi kỹ lại ít ai nói chuẩn? "
            "Bởi vì não mình thường tự điền phần còn thiếu cho nhanh khỏi mất sức suy nghĩ. "
            "Nghe xong thấy có giật mình nhẹ không? Các bạn thấy thế nào?"
        ),
        "tu_khoa_nen": "abstract waves light",
    },
    {
        "chu_de": "CHIÊM NGHIỆM ĐỜI SỐNG",
        "tieu_de": "Im lặng đúng lúc đôi khi sắc bén hơn cãi thắng một trận",
        "loi_doc": (
            "Có những cuộc tranh luận càng cố chứng minh mình đúng thì càng tốn sức. "
            "Người điềm tĩnh thường chọn lùi một bước để nhìn rõ bản chất sự việc trước khi lên tiếng. "
            "Gặp chuyện kiểu này, các bạn thấy thế nào?"
        ),
        "tu_khoa_nen": "city night rain reflection",
    },
    {
        "chu_de": "GÓC NHÌN DÍ DỎM",
        "tieu_de": "Kế hoạch thì vẽ rất đẹp nhưng thực tế lại thích chơi trò lật kèo",
        "loi_doc": (
            "Tối hôm trước lên lịch chỉnh chu từng bước, sáng hôm sau mở mắt ra là thấy kế hoạch đi một đường, "
            "việc phát sinh đi một nẻo. Đúng là đời không bao giờ thiếu tình huống bất ngờ. "
            "Các bạn thấy thế nào?"
        ),
        "tu_khoa_nen": "coffee morning desk work",
    },
]

TRUY_VAN_SAN_TIN = "(bizarre OR strange OR viral OR xôn xao OR kỳ lạ OR khám phá)"
TU_KHOA_LOAI_BO = [
    "tự tử", "treo cổ", "nhảy cầu", "tự sát", "suicide", "cảnh nóng", "khiêu dâm", "lộ clip nhạy cảm"
]


def tai_lich_su():
    if os.path.exists(FILE_LICH_SU):
        try:
            with open(FILE_LICH_SU, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return set(data)
        except Exception:
            pass
    return set()


def luu_lich_su(da_gui):
    with open(FILE_LICH_SU, "w", encoding="utf-8") as f:
        json.dump(sorted(list(da_gui)), f, ensure_ascii=False, indent=2)


def tai_font(co_chu, dam=True):
    ds_font = [
        "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if dam else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if dam else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in ds_font:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, co_chu)
            except Exception:
                continue
    return ImageFont.load_default()


def san_y_tuong_moi_tu_rss():
    q = urllib.parse.quote(f"{TRUY_VAN_SAN_TIN} when:2d")
    url = f"https://news.google.com/rss/search?q={q}&hl=vi&gl=VN&ceid=VN:vi"
    try:
        feed = feedparser.parse(url)
        for entry in getattr(feed, "entries", [])[:15]:
            raw_title = getattr(entry, "title", "")
            tieu_de = re.sub(r"<[^>]+>", " ", raw_title)
            tieu_de = html.unescape(re.sub(r"\s+", " ", tieu_de)).strip()
            tieu_de = re.sub(r"\s+-\s+[^-]+$", "", tieu_de).strip()
            if not tieu_de:
                continue
            if any(bad in tieu_de.lower() for bad in TU_KHOA_LOAI_BO):
                continue
            mo_dau = random.choice([
                "Chuyện này đang khiến nhiều người phải dừng lại suy ngẫm: ",
                "Vừa nổi lên một ý tưởng khá thú vị để bàn luận: ",
                "Nghe qua câu chuyện này xem có góc nhìn nào mới không: ",
            ])
            loi_doc = f"{mo_dau}{tieu_de}. Các bạn thấy thế nào?"
            return {
                "id": f"tin::{tieu_de}",
                "chu_de": "SĂN TIN & SÁNG TÁC",
                "tieu_de": tieu_de,
                "loi_doc": loi_doc,
                "tu_khoa_nen": "breaking news modern city",
            }
    except Exception as e:
        print("Lỗi săn tin RSS:", e)
    return None


def tai_video_nen_pexels(tu_khoa, file_video_nen):
    if not PEXELS_API_KEY:
        return False
    url = (
        "https://api.pexels.com/videos/search"
        f"?query={urllib.parse.quote(tu_khoa)}&orientation=portrait&size=medium&per_page=6"
    )
    headers = {"Authorization": PEXELS_API_KEY}
    try:
        res = requests.get(url, headers=headers, timeout=15)
        if res.status_code != 200:
            return False
        videos = res.json().get("videos", [])
        if not videos:
            return False
        chon = random.choice(videos)
        for vf in chon.get("video_files", []):
            if vf.get("quality") in ("hd", "sd") and vf.get("width", 0) <= 1080:
                link_mp4 = vf.get("link", "")
                if link_mp4:
                    r_vid = requests.get(link_mp4, timeout=30)
                    if r_vid.status_code == 200:
                        with open(file_video_nen, "wb") as f:
                            f.write(r_vid.content)
                        return True
    except Exception as e:
        print("Lỗi tải video Pexels:", e)
    return False


async def tao_giong_doc(van_ban, file_mp3):
    communicate = edge_tts.Communicate(van_ban, GIONG_DOC, rate="+8%")
    await communicate.save(file_mp3)


def ve_anh_tuoi(bai, file_anh_ra):
    W, H = 1140, 2028
    nen_r, nen_g, nen_b = bai["mau_nen"]
    nhan_r, nhan_g, nhan_b = bai["mau_nhan"]

    img = Image.new("RGB", (W, H), (nen_r, nen_g, nen_b))
    draw = ImageDraw.Draw(img)

    tam_x, tam_y = W // 2, 530
    draw.ellipse(
        [(tam_x - 240, tam_y - 240), (tam_x + 240, tam_y + 240)],
        fill=(min(nen_r + 24, 255), min(nen_g + 24, 255), min(nen_b + 24, 255)),
        outline=(nhan_r, nhan_g, nhan_b),
        width=6,
    )

    font_emoji = tai_font(200, dam=True)
    bieu_tuong = bai["bieu_tuong"]
    bbox_e = draw.textbbox((0, 0), bieu_tuong, font=font_emoji)
    ew, eh = bbox_e[2] - bbox_e[0], bbox_e[3] - bbox_e[1]
    draw.text((tam_x - ew // 2 - bbox_e[0], tam_y - eh // 2 - bbox_e[1]), bieu_tuong, font=font_emoji, fill=(255, 255, 255))

    nhan = bai["nhan"]
    font_nhan = tai_font(62, dam=True)
    bbox_t = draw.textbbox((0, 0), nhan, font=font_nhan)
    tw, th = bbox_t[2] - bbox_t[0], bbox_t[3] - bbox_t[1]
    hop_y1 = 830
    draw.rounded_rectangle(
        [(tam_x - tw // 2 - 36, hop_y1), (tam_x + tw // 2 + 36, hop_y1 + th + 32)],
        radius=24,
        fill=(nhan_r, nhan_g, nhan_b),
    )
    draw.text((tam_x - tw // 2 - bbox_t[0], hop_y1 + 14 - bbox_t[1]), nhan, font=font_nhan, fill=(15, 15, 20))

    draw.rounded_rectangle([(70, 985), (1070, 1795)], radius=32, fill=(10, 12, 20))
    font_cau = tai_font(43, dam=True)
    font_chot = tai_font(48, dam=True)
    y_hien_tai = 1040

    for idx, cau in enumerate(bai["dong_chu"]):
        la_chot = idx == len(bai["dong_chu"]) - 1
        font_dung = font_chot if la_chot else font_cau
        mau_chu = (nhan_r, nhan_g, nhan_b) if la_chot else (248, 250, 252)
        if la_chot:
            y_hien_tai += 24
        for dong in textwrap.wrap(cau, width=30):
            bb = draw.textbbox((0, 0), dong, font=font_dung)
            dw, dh = bb[2] - bb[0], bb[3] - bb[1]
            draw.text(((W - dw) // 2 - bb[0], y_hien_tai), dong, font=font_dung, fill=mau_chu)
            y_hien_tai += dh + 18

    img.save(file_anh_ra, quality=95)


def dung_video_tuoi(bai, file_mp4):
    thoi_luong = 11.0
    file_anh = "temp_tuoi.jpg"
    ve_anh_tuoi(bai, file_anh)
    audio_im = AudioClip(lambda t: 0.0, duration=thoi_luong, fps=44100)
    clip = (
        ImageClip(file_anh)
        .with_duration(thoi_luong)
        .resized(lambda t: 1.0 + 0.04 * (t / thoi_luong))
        .cropped(width=1080, height=1920, x_center=570, y_center=1014)
        .with_audio(audio_im)
    )
    clip.write_videofile(file_mp4, fps=24, codec="libx264", audio_codec="aac", logger=None)
    clip.close()
    audio_im.close()


def dung_video_sang_tac(bai, file_mp4):
    file_mp3 = "temp_voice.mp3"
    file_overlay = "temp_overlay.png"
    file_nen = "temp_bg.mp4"

    asyncio.run(tao_giong_doc(bai["loi_doc"], file_mp3))
    audio = AudioFileClip(file_mp3)
    thoi_luong = audio.duration + 0.5

    W, H = 1080, 1920
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    draw.rounded_rectangle([(45, 140), (1035, 760)], radius=28, fill=(10, 14, 24, 215))
    draw.rounded_rectangle([(70, 168), (1010, 242)], radius=14, fill=(234, 179, 8, 250))

    font_muc = tai_font(34, dam=True)
    draw.text((95, 186), bai["chu_de"], font=font_muc, fill=(15, 18, 28, 255))

    font_td = tai_font(52, dam=True)
    y_text = 280
    for dong in textwrap.wrap(bai["tieu_de"], width=28)[:5]:
        draw.text((75, y_text), dong, font=font_td, fill=(255, 255, 255, 255))
        y_text += 72

    draw.rounded_rectangle([(60, 1640), (1020, 1745)], radius=22, fill=(10, 14, 24, 215))
    font_chot = tai_font(38, dam=True)
    draw.text((295, 1672), "Các bạn thấy thế nào?", font=font_chot, fill=(250, 204, 21, 255))
    overlay.save(file_overlay)

    if tai_video_nen_pexels(bai.get("tu_khoa_nen", "abstract light"), file_nen):
        nen_raw = VideoFileClip(file_nen).without_audio()
        nen_loop = nen_raw.with_effects([vfx.Loop(duration=thoi_luong)])
        ti_le = max(1080 / nen_loop.w, 1920 / nen_loop.h)
        nen_fit = (
            nen_loop.resized(ti_le)
            .cropped(width=1080, height=1920, x_center=int(nen_loop.w * ti_le / 2), y_center=int(nen_loop.h * ti_le / 2))
        )
        lop_chu = ImageClip(file_overlay).with_duration(thoi_luong)
        final_clip = CompositeVideoClip([nen_fit, lop_chu]).with_audio(audio)
        final_clip.write_videofile(file_mp4, fps=24, codec="libx264", audio_codec="aac", logger=None)
        final_clip.close()
        nen_raw.close()
    else:
        nen_mau = Image.new("RGB", (1080, 1920), (18, 24, 40))
        ov = Image.open(file_overlay).convert("RGBA")
        nen_mau.paste(ov, (0, 0), ov)
        nen_mau.save("temp_fb.jpg", quality=92)
        clip = ImageClip("temp_fb.jpg").with_duration(thoi_luong).with_audio(audio)
        clip.write_videofile(file_mp4, fps=24, codec="libx264", audio_codec="aac", logger=None)
        clip.close()

    audio.close()


def gui_video_telegram(file_mp4, caption):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendVideo"
    try:
        with open(file_mp4, "rb") as vid:
            files = {"video": vid}
            data = {
                "chat_id": CHAT_ID,
                "caption": caption[:1000],
                "supports_streaming": True,
            }
            res = requests.post(url, data=data, files=files, timeout=60)
            return res.status_code == 200
    except Exception as e:
        print("Lỗi gửi video Telegram:", e)
        return False


def chay_da_nhiem():
    da_gui = tai_lich_su()
    tong_gui = 0
    co_moi = False

    # 1. Dựng 1 video dạng Tuổi & Thâm thúy (chữ tự đọc)
    tuoi_chua = [b for b in KHO_TUOI if f"tuoi::{b['nhan']}" not in da_gui]
    if not tuoi_chua:
        tuoi_chua = list(KHO_TUOI)
    bai_tuoi = random.choice(tuoi_chua)
    f_tuoi = "video_1.mp4"
    try:
        dung_video_tuoi(bai_tuoi, f_tuoi)
        if gui_video_telegram(f_tuoi, f"✨ {bai_tuoi['nhan']} — Các bạn thấy thế nào?"):
            da_gui.add(f"tuoi::{bai_tuoi['nhan']}")
            tong_gui += 1
            co_moi = True
    except Exception as e:
        print("Lỗi video tuổi:", e)

    # 2. Dựng 1 video sáng tác từ kho khám phá / đời sống / dí dỏm
    st_chua = [b for b in KHO_SANG_TAC if f"st::{b['tieu_de']}" not in da_gui]
    if not st_chua:
        st_chua = list(KHO_SANG_TAC)
    bai_st = random.choice(st_chua)
    f_st = "video_2.mp4"
    try:
        dung_video_sang_tac(bai_st, f_st)
        if gui_video_telegram(f_st, f"💡 [{bai_st['chu_de']}] {bai_st['tieu_de']}"):
            da_gui.add(f"st::{bai_st['tieu_de']}")
            tong_gui += 1
            co_moi = True
    except Exception as e:
        print("Lỗi video sáng tác:", e)

    # 3. Săn thêm 1 ý tưởng mới từ RSS rồi tự viết lại lời dẫn
    bai_san = san_y_tuong_moi_tu_rss()
    if bai_san and bai_san["id"] not in da_gui:
        f_san = "video_3.mp4"
        try:
            dung_video_sang_tac(bai_san, f_san)
            if gui_video_telegram(f_san, f"🔎 [{bai_san['chu_de']}] {bai_san['tieu_de']}"):
                da_gui.add(bai_san["id"])
                tong_gui += 1
                co_moi = True
        except Exception as e:
            print("Lỗi video săn ý tưởng:", e)

    if co_moi:
        luu_lich_su(da_gui)

    print(f"Hoàn tất chu kỳ đa nhiệm. Đã gửi {tong_gui} video.")


if __name__ == "__main__":
    chay_da_nhiem()
