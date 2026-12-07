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
from moviepy import AudioFileClip, CompositeVideoClip, ImageClip, VideoFileClip, vfx
from PIL import Image, ImageDraw, ImageFont

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("CHAT_ID", "").strip()
PEXELS_API_KEY = os.environ.get("PEXELS_API_KEY", "").strip()

# Số video gửi mỗi lần chạy (tăng lên nếu muốn gom nhiều hơn, ví dụ 5 - 6)
SO_VIDEO_MOI_LAN = 5

# Nhiều cụm truy vấn để thu thập rộng tin hot, drama, va chạm, pháp luật, chuyện lạ
DANH_SACH_TRUY_VAN = [
    ("DRAMA & MXH", "(tiktoker OR streamer OR hotgirl OR idol OR chủ shop OR livestream) (bóc phốt OR lùm xùm OR tranh cãi OR bị bắt OR xin lỗi)"),
    ("NÓNG & XÔN XAO", "(xôn xao OR gây chú ý OR phẫn nộ OR bức xúc OR sự việc gây tranh cãi)"),
    ("PHÁP LUẬT NÓNG", "(bắt giữ OR tạm giữ OR khởi tố OR triệt phá OR điều tra vụ việc)"),
    ("GIAO THÔNG & SỰ CỐ", "(quái xế OR đua xe OR camera hành trình OR tai nạn giao thông OR va chạm)"),
    ("CHUYỆN LẠ ĐỜI SỐNG", "(kỳ lạ OR hy hữu OR bất ngờ OR lừa đảo thủ đoạn mới OR cảnh báo nóng)"),
]

TU_KHOA_LOAI_BO = [
    "tự tử", "treo cổ", "nhảy cầu", "tự sát", "cảnh nóng", "khiêu dâm", "lộ clip nhạy cảm"
]

FILE_LICH_SU = "da_gui.json"
GIONG_DOC = "vi-VN-NamMinhNeural"

MO_DAU_DU_DAU_DUOI = [
    "Chuyện đang làm mạng xã hội bàn tán rôm rả: ",
    "Vừa nổi lên một vụ khiến nhiều người chú ý: ",
    "Nghe qua diễn biến này xem sao: ",
    "Thêm một câu chuyện đang được chia sẻ nhiều: ",
]

CHUYEN_Y_DU_DAU_DUOI = [
    "Theo thông tin ghi nhận, ",
    "Diễn biến cụ thể là ",
    "Điểm đáng chú ý nằm ở chỗ ",
]

KET_DU_DAU_DUOI = [
    "Góc nhìn của bạn về vụ này thế nào?",
    "Theo bạn thì cách xử lý như vậy hợp lý chưa?",
    "Để lại bình luận phía dưới nếu bạn có thêm góc nhìn nhé.",
]

MO_DAU_THA_THINH = [
    "Khoan đã, vụ gì mà đang gây xôn xao thế này? ",
    "Nhìn qua thôi đã thấy có gì đó không bình thường rồi: ",
    "Chuyện gì đây mà dân mạng đang réo tên ầm ầm? ",
    "Tự nhiên nổi lên pha này khiến ai cũng phải ngoái nhìn: ",
]

KET_THA_THINH = [
    "Rốt cuộc là chuyện gì vậy? Ai nắm rõ nhảy vào giải ngố đi!",
    "Nghe tới đây là thấy tò mò rồi đấy, vụ này thực hư sao đây?",
    "Còn đoạn sau nữa mà chưa hé lộ hết, ai biết vào bình luận xem nào!",
]


def tao_url_rss(tu_khoa):
    q = urllib.parse.quote(f"{tu_khoa} when:2d")
    return f"https://news.google.com/rss/search?q={q}&hl=vi&gl=VN&ceid=VN:vi"


def lam_sach_van_ban(raw_html):
    text = re.sub(r"<[^>]+>", " ", raw_html or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+-\s+[^-]+$", "", text).strip()
    return text


def doi_cach_dien_dat(text):
    thay_the = [
        (r"\bbị bắt\b", "chính thức bị lực lượng chức năng sờ gáy"),
        (r"\btạm giữ\b", "bị đưa về làm việc và tạm giữ"),
        (r"\bkhởi tố\b", "đã bị cơ quan điều tra ra quyết định khởi tố"),
        (r"\btriệt phá\b", "bị đánh sập và xử lý"),
        (r"\bbóc phốt\b", "bị cư dân mạng mổ xẻ và chỉ ra nhiều điểm tranh cãi"),
        (r"\blùm xùm\b", "sóng gió đang gây bàn tán"),
        (r"\blừa đảo\b", "dùng chiêu trò giăng bẫy chiếm đoạt"),
        (r"\bđua xe\b", "tụ tập chạy ẩu, nẹt pô gây náo loạn"),
        (r"\btai nạn\b", "xảy ra sự cố va chạm trên đường"),
    ]
    ket_qua = text
    for mau, thay in thay_the:
        ket_qua = re.sub(mau, thay, ket_qua, flags=re.IGNORECASE)
    return ket_qua


def tao_kich_ban(tieu_de, tom_tat, kieu_ke):
    y_chinh = doi_cach_dien_dat(tieu_de)
    phu_y = doi_cach_dien_dat(tom_tat)
    phu_y_gon = phu_y[:155].rsplit(" ", 1)[0] if len(phu_y) > 155 else phu_y

    if kieu_ke == "THA_THINH":
        loi = f"{random.choice(MO_DAU_THA_THINH)}{y_chinh}. {random.choice(KET_THA_THINH)}"
    else:
        loi = f"{random.choice(MO_DAU_DU_DAU_DUOI)}{y_chinh}. "
        if phu_y_gon and phu_y_gon.lower() not in y_chinh.lower():
            loi += f"{random.choice(CHUYEN_Y_DU_DAU_DUOI)}{phu_y_gon}. "
        loi += random.choice(KET_DU_DAU_DUOI)

    if len(loi) > 480:
        loi = loi[:480].rsplit(" ", 1)[0] + "."
    return loi


def lay_anh_tu_trang_dich(url_google_news):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    try:
        res = requests.get(url_google_news, headers=headers, timeout=12, allow_redirects=True)
        if res.status_code == 200:
            m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', res.text, re.I)
            if not m:
                m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', res.text, re.I)
            if m:
                return html.unescape(m.group(1))
    except Exception as e:
        print("Không lấy được ảnh og:image:", e)
    return ""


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


async def tao_file_giong_doc(van_ban, file_mp3):
    communicate = edge_tts.Communicate(van_ban, GIONG_DOC, rate="+10%")
    await communicate.save(file_mp3)


def tai_font(co_chu, dam=True):
    ds_font = [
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


def ve_khung_do_hoa_dep(chuyen_muc, tieu_de, url_anh, kieu_ke, file_anh_ra):
    """Dựng khung hình dọc 1140x2028 có bố cục thẻ, dải màu nhấn và ảnh bài báo nếu tải được."""
    W, H = 1140, 2028
    mau_chu_de = {
        "DRAMA & MXH": ((28, 16, 36), (244, 63, 94)),
        "NÓNG & XÔN XAO": ((36, 18, 16), (239, 68, 68)),
        "PHÁP LUẬT NÓNG": ((18, 24, 42), (59, 130, 246)),
        "GIAO THÔNG & SỰ CỐ": ((34, 24, 14), (245, 158, 11)),
        "CHUYỆN LẠ ĐỜI SỐNG": ((16, 32, 34), (20, 184, 166)),
    }
    nen_chinh, mau_nhan = mau_chu_de.get(chuyen_muc, ((20, 24, 38), (220, 38, 38)))

    img = Image.new("RGB", (W, H), nen_chinh)
    draw = ImageDraw.Draw(img)

    # Dải trang trí góc & khung thẻ chính
    draw.rectangle([(0, 0), (W, 26)], fill=mau_nhan)
    draw.rounded_rectangle([(55, 85), (W - 55, H - 85)], radius=36, fill=(14, 18, 28), outline=mau_nhan, width=4)

    # Huy hiệu chuyên mục + kiểu kể
    nhan_che_do = "THẢ THÍNH • VỤ GÌ VẬY?" if kieu_ke == "THA_THINH" else "KỂ ĐỦ ĐẦU ĐUÔI"
    draw.rounded_rectangle([(95, 130), (620, 200)], radius=18, fill=mau_nhan)
    draw.rounded_rectangle([(640, 130), (1045, 200)], radius=18, fill=(38, 46, 68))

    font_badge = tai_font(30, dam=True)
    draw.text((118, 148), chuyen_muc, font=font_badge, fill=(255, 255, 255))
    draw.text((665, 148), nhan_che_do, font=font_badge, fill=(255, 232, 102))

    # Tiêu đề lớn nổi bật
    font_td = tai_font(54, dam=True)
    cac_dong = textwrap.wrap(tieu_de, width=27)[:4]
    y_td = 240
    for dong in cac_dong:
        draw.text((95, y_td), dong, font=font_td, fill=(255, 255, 255))
        y_td += 72

    # Vùng ảnh bài báo hoặc thẻ minh họa nhiều tầng khi thiếu ảnh
    vung_top = max(y_td + 30, 560)
    vung_day = 1660
    vung_w = W - 190
    vung_h = vung_day - vung_top

    anh_bai = None
    if url_anh:
        try:
            r = requests.get(url_anh, timeout=15)
            if r.status_code == 200:
                with open("temp_raw.jpg", "wb") as f:
                    f.write(r.content)
                anh_bai = Image.open("temp_raw.jpg").convert("RGB")
        except Exception as e:
            print("Lỗi tải ảnh:", e)

    draw.rounded_rectangle([(95, vung_top), (W - 95, vung_day)], radius=28, fill=(24, 30, 46))
    if anh_bai:
        ti_le = min((vung_w - 24) / anh_bai.width, (vung_h - 24) / anh_bai.height)
        mw = max(1, int(anh_bai.width * ti_le))
        mh = max(1, int(anh_bai.height * ti_le))
        anh_crop = anh_bai.resize((mw, mh), Image.Resampling.LANCZOS)
        px = 95 + (vung_w - mw) // 2
        py = vung_top + (vung_h - mh) // 2
        img.paste(anh_crop, (px, py))
    else:
        # Khung minh họa có điểm nhấn khi bài không trả về ảnh
        mid_y = vung_top + vung_h // 2
        draw.rounded_rectangle([(150, mid_y - 120), (W - 150, mid_y + 120)], radius=24, fill=mau_nhan)
        font_minh_hoa = tai_font(46, dam=True)
        dong_mh = textwrap.wrap(
            "VỤ NÀY ĐANG GÂY CHÚ Ý TRÊN MẠNG" if kieu_ke == "THA_THINH" else "TỔNG HỢP DIỄN BIẾN SỰ VIỆC",
            width=26,
        )
        ym = mid_y - 55
        for dm in dong_mh:
            bb = draw.textbbox((0, 0), dm, font=font_minh_hoa)
            dw = bb[2] - bb[0]
            draw.text(((W - dw) // 2 - bb[0], ym), dm, font=font_minh_hoa, fill=(255, 255, 255))
            ym += 62

    # Thanh chân khung
    font_foot = tai_font(34, dam=True)
    thong_diep_chan = (
        "Vụ này là sao đây? Vào bình luận xem nào!"
        if kieu_ke == "THA_THINH"
        else "Bình luận góc nhìn của bạn ở phía dưới nhé!"
    )
    bb_f = draw.textbbox((0, 0), thong_diep_chan, font=font_foot)
    fw = bb_f[2] - bb[0] if False else (bb_f[2] - bb_f[0])
    draw.text(((W - fw) // 2 - bb_f[0], 1720), thong_diep_chan, font=font_foot, fill=(255, 232, 102))

    img.save(file_anh_ra, quality=95)


def dung_video_mp4(chuyen_muc, tieu_de, url_anh, loi_doc, kieu_ke, file_mp4):
    file_mp3 = "temp_voice.mp3"
    file_anh = "temp_card.jpg"
    file_nen = "temp_bg.mp4"

    asyncio.run(tao_file_giong_doc(loi_doc, file_mp3))
    ve_khung_do_hoa_dep(chuyen_muc, tieu_de, url_anh, kieu_ke, file_anh)

    audio = AudioFileClip(file_mp3)
    thoi_luong = audio.duration + 0.5

    # Ảnh thẻ zoom nhẹ và căn vừa khung dọc 1080x1920
    clip_the = (
        ImageClip(file_anh)
        .with_duration(thoi_luong)
        .resized(lambda t: 1.0 + 0.04 * (t / max(thoi_luong, 1)))
        .cropped(width=1080, height=1920, x_center=570, y_center=1014)
    )

    if PEXELS_API_KEY and tai_video_nen_pexels("abstract dark neon motion", file_nen):
        nen_raw = VideoFileClip(file_nen).without_audio()
        nen_loop = nen_raw.with_effects([vfx.Loop(duration=thoi_luong)])
        ti_le = max(1080 / nen_loop.w, 1920 / nen_loop.h)
        nen_fit = (
            nen_loop.resized(ti_le)
            .cropped(width=1080, height=1920, x_center=int(nen_loop.w * ti_le / 2), y_center=int(nen_loop.h * ti_le / 2))
            .with_opacity(0.28)
        )
        final_clip = CompositeVideoClip([nen_fit, clip_the]).with_audio(audio)
        final_clip.write_videofile(file_mp4, fps=24, codec="libx264", audio_codec="aac", logger=None)
        final_clip.close()
        nen_raw.close()
    else:
        final_clip = clip_the.with_audio(audio)
        final_clip.write_videofile(file_mp4, fps=24, codec="libx264", audio_codec="aac", logger=None)
        final_clip.close()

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


def thu_thap_danh_sach_tin():
    ds_tin = []
    for chuyen_muc, tu_khoa in DANH_SACH_TRUY_VAN:
        feed = feedparser.parse(tao_url_rss(tu_khoa))
        for entry in getattr(feed, "entries", [])[:15]:
            link = getattr(entry, "link", "").strip()
            tieu_de = lam_sach_van_ban(getattr(entry, "title", ""))
            tom_tat = lam_sach_van_ban(getattr(entry, "summary", ""))
            if not tieu_de:
                continue
            if any(bad in f"{tieu_de} {tom_tat}".lower() for bad in TU_KHOA_LOAI_BO):
                continue
            ds_tin.append({
                "chuyen_muc": chuyen_muc,
                "tieu_de": tieu_de,
                "tom_tat": tom_tat,
                "link": link,
            })
    random.shuffle(ds_tin)
    return ds_tin


def chay_quet_nhieu_tin():
    da_gui = tai_lich_su()
    ds_tin = thu_thap_danh_sach_tin()
    tong_gui = 0
    co_moi = False

    for tin in ds_tin:
        if tong_gui >= SO_VIDEO_MOI_LAN:
            break
        tieu_de = tin["tieu_de"]
        if tieu_de in da_gui:
            continue

        # Luân phiên: 1 clip đủ đầu đuôi, 1 clip thả thính "vụ gì vậy"
        kieu_ke = "THA_THINH" if (tong_gui % 2 == 1) else "DU_DAU_DUOI"
        url_anh = lay_anh_tu_trang_dich(tin["link"])
        loi_doc = tao_kich_ban(tieu_de, tin["tom_tat"], kieu_ke)

        file_mp4 = f"tin_hot_{tong_gui + 1}.mp4"
        try:
            dung_video_mp4(tin["chuyen_muc"], tieu_de, url_anh, loi_doc, kieu_ke, file_mp4)
            nhãn_kieu = "Thả thính (Vụ gì vậy?)" if kieu_ke == "THA_THINH" else "Kể đủ đầu đuôi"
            tom_tat_xem = tin["tom_tat"][:220] if tin["tom_tat"] else "Chưa có tóm tắt dài từ nguồn."
            caption = (
                f"🔥 [{tin['chuyen_muc']}] • {nhãn_kieu}\n"
                f"📌 {tieu_de}\n"
                f"📝 Thông tin nhanh: {tom_tat_xem}\n"
                f"🔗 Nguồn: {tin['link']}"
            )
            if gui_video_telegram(file_mp4, caption):
                da_gui.add(tieu_de)
                tong_gui += 1
                co_moi = True
                print(f"Đã gửi [{nhãn_kieu}]: {tieu_de}")
        except Exception as e:
            print("Lỗi dựng/gửi video:", e)

    if co_moi:
        luu_lich_su(da_gui)

    print(f"Hoàn tất. Đã thu thập & gửi {tong_gui}/{len(ds_tin)} tin ứng viên.")


if __name__ == "__main__":
    chay_quet_nhieu_tin()
