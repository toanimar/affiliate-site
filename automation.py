
import os
import json
from dotenv import load_dotenv
import google.generativeai as genai
from supabase import create_client, Client

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not GEMINI_API_KEY or not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Lỗi: Thiếu biến môi trường cấu hình bắt buộc trong hệ thống!")

# Cấu hình Gemini API
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")

# Khởi tạo Supabase Client với service_role key
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def generate_deal_content(software_name: str, affiliate_link: str):
    prompt = f"""
    Bạn là một chuyên gia Content SEO và Data Analyst. Hãy tạo nội dung đánh giá/mã giảm giá chuẩn SEO/GEO cho phần mềm: {software_name}.
    Yêu cầu trả về kết quả DUY NHẤT bằng định dạng JSON chuẩn (tuyệt đối không kèm markdown ```json hay chữ giải thích bên ngoài), với các trường sau:
    - "slug": dạng kebab-case của tên phần mềm kèm discount code 2026 (ví dụ: notion-ai-discount-code-2026)
    - "software_name": "{software_name}"
    - "meta_title": Tiêu đề chuẩn SEO dưới 60 ký tự, hấp dẫn, chứa từ khóa
    - "meta_description": Mô tả chuẩn SEO dưới 150 ký tự, có kêu gọi hành động
    - "h1_title": Tiêu đề H1 lớn cho trang landing page
    - "content_json": Chuỗi mã HTML đánh giá chi tiết (tối thiểu 3 đoạn: Tổng quan, Lợi ích, Hướng dẫn nhận ưu đãi)
    - "affiliate_link": "{affiliate_link}"
    - "status": "published"
    """
    
    response = model.generate_content(prompt)
    clean_text = response.text.strip()
    
    # Làm sạch chuỗi phản hồi nếu AI lỡ bọc markdown
    if clean_text.startswith("```json"):
        clean_text = clean_text[7:]
    if clean_text.endswith("```"):
        clean_text = clean_text[:-3]
        
    return json.loads(clean_text.strip())

def push_to_supabase(data: dict):
    try:
        # Sử dụng upsert dựa trên unique key là 'slug' để tự động cập nhật nếu đã tồn tại
        response = supabase.table("affiliate_deals").upsert(data, on_conflict="slug").execute()
        print(f"Thành công: Đã đồng bộ sản phẩm [{data['software_name']}] lên Supabase!")
        return response
    except Exception as e:
        print(f"Lỗi khi đẩy dữ liệu lên Supabase: {e}")
        raise e

if __name__ == "__main__":
    # Cấu hình sản phẩm mẫu tự động chạy
    target_software = "Notion AI"
    target_aff_link = "[https://partnerstack.com/notion?id=your-tracking-id](https://partnerstack.com/notion?id=your-tracking-id)"
    
    print(f"Đang yêu cầu Gemini AI phân tích và viết bài cho: {target_software}...")
    deal_data = generate_deal_content(target_software, target_aff_link)
    
    print("Đang đồng bộ dữ liệu vào kho Supabase...")
    push_to_supabase(deal_data)
