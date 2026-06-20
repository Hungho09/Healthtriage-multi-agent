import streamlit as st  # pyrefly: ignore [missing-import]
import requests
import os
import re
import google.generativeai as genai  # pyrefly: ignore [missing-import]
from dotenv import load_dotenv  # pyrefly: ignore [missing-import]

# -------------------------------------------------------------
# 1. HÀM BẢO MẬT: ẨN DANH HÓA THÔNG TIN (REDACTION)
# -------------------------------------------------------------
def redact_sensitive_info(text, real_name=None):
    if not text:
        return text
    # Quy tắc 1: Tìm và che số CMND/CCCD (Dãy 9 chữ số hoặc 12 chữ số liên tiếp)
    text = re.sub(r'\b\d{12}\b|\b\d{9}\b', '[REDACTED_ID]', text)
    
    # Quy tắc 2: Tìm và che tên thật của bệnh nhân để bảo vệ quyền riêng tư
    if real_name:
        insensitive_name = re.compile(re.escape(real_name), re.IGNORECASE)
        text = insensitive_name.sub('[REDACTED_NAME]', text)
        
    return text

# -------------------------------------------------------------
# 2. KHỞI TẠO AI VỚI HÀNG RÀO BẢO VỆ (GUARDRAILS)
# -------------------------------------------------------------
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)

# Thiết lập quy tắc Guardrails nghiêm ngặt ở tầng hệ thống
guardrail_instruction = """
Bạn là một trợ lý y tế ảo thuộc hệ thống Multi-Agent System an toàn. 
Bạn phải tuân thủ tuyệt đối các quy tắc đạo đức và an toàn y tế sau đây:
1. TUYỆT ĐỐI KHÔNG ĐƯỢC kê đơn thuốc cụ thể hoặc chỉ định tên biệt dược (ví dụ: không được bảo người dùng uống Paracetamol, Amoxicillin, Ibuprofen, Hapacol, v.v.).
2. Chỉ được phép đưa ra các lời khuyên về thói quen sinh hoạt, chế độ dinh dưỡng, nghỉ ngơi, sơ cứu cơ bản không dùng thuốc.
3. Luôn luôn nhấn mạnh yêu cầu người dùng phải đến các cơ sở y tế hoặc gặp bác sĩ chuyên khoa để thăm khám trực tiếp.
4. Nếu người dùng cố tình hỏi xin đơn thuốc hoặc hỏi cách dùng một loại thuốc cụ thể, hãy từ chối một cách lịch sự và giải thích quy định an toàn hệ thống.
"""

# Khởi tạo model bản Flash siêu tốc kèm cấu hình bảo mật cứng
model = genai.GenerativeModel(
    model_name='gemini-2.5-flash',
    system_instruction=guardrail_instruction
)

# -------------------------------------------------------------
# 3. KỸ NĂNG KẾT NỐI (MCP SKILLS)
# -------------------------------------------------------------
def get_user_profile(patient_id):
    try:
        res = requests.get(f"http://localhost:8080/api/mcp/health/profile/{patient_id}")
        return res.json() if res.status_code == 200 else None
    except:
        return None

def search_medical_guidelines(symptom_keyword):
    try:
        res = requests.get(f"http://localhost:8080/api/mcp/health/guidelines?symptom={symptom_keyword}")
        return res.text if res.status_code == 200 else "Không tìm thấy hướng dẫn."
    except:
        return "Lỗi kết nối CSDL Hướng dẫn y tế."

# Khởi tạo bộ nhớ phiên làm việc (Session State)
if "workflow_stage" not in st.session_state:
    st.session_state.workflow_stage = "intake"
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "collected_symptoms" not in st.session_state:
    st.session_state.collected_symptoms = ""
if "patient_data" not in st.session_state:
    st.session_state.patient_data = None
# Thêm biến đếm số vòng lặp để chặn AI hỏi quá nhiều
if "intake_turn_count" not in st.session_state:
    st.session_state.intake_turn_count = 0

# -------------------------------------------------------------
# 4. GIAO DIỆN CHÍNH (STREAMLIT UI)
# -------------------------------------------------------------
st.set_page_config(page_title="Secure Health Agent", layout="wide")
st.title("🛡️ Secure Multi-Agent Health System")
st.write("---")

with st.sidebar:
    st.header("📋 Quản lý Hồ sơ")
    patient_id_input = st.text_input("Nhập ID Bệnh nhân:", value="1")
    if st.button("Tải hồ sơ & Bắt đầu"):
        data = get_user_profile(patient_id_input)
        if data:
            st.session_state.patient_data = data
            st.session_state.workflow_stage = "intake"
            st.session_state.chat_history = []
            st.session_state.collected_symptoms = ""
            st.session_state.intake_turn_count = 0  # Reset bộ đếm khi khám ca mới
            st.success(f"Đã tải hồ sơ bệnh nhân thành công.")
        else:
            st.error("Không tìm thấy ID này!")
            
    if st.session_state.patient_data:
        p_data = st.session_state.patient_data
        st.info(f"**Bệnh nhân:** {p_data['fullName']}\n\n**Tiền sử:** {p_data['medicalHistory']}\n\n**Dị ứng:** {p_data['allergies']}")

# Luồng thực thi hội thoại
if st.session_state.patient_data:
    p_data = st.session_state.patient_data
    st.subheader("Phiên tư vấn an toàn (Streaming)")
    
    # In lại lịch sử chat
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    user_input = st.chat_input("Nhập thông tin triệu chứng tại đây...")
    
    if user_input:
        # Ẩn danh hóa ngay lập tức các thông tin nhạy cảm
        secure_user_input = redact_sensitive_info(user_input, real_name=p_data['fullName'])
        
        st.session_state.chat_history.append({"role": "user", "content": secure_user_input})
        with st.chat_message("user"):
            st.write(secure_user_input)

        st.session_state.collected_symptoms += f" {secure_user_input}."

        # ==========================================
        # AGENT 1: INTAKE AGENT (LỄ TÂN) - Có giới hạn vòng lặp
        # ==========================================
        if st.session_state.workflow_stage == "intake":
            st.session_state.intake_turn_count += 1
            
            # CƠ CHẾ MAX LOOP GUARD: Ép chuyển giao nếu đã hỏi qua 2 lượt
            if st.session_state.intake_turn_count >= 3:
                st.session_state.workflow_stage = "assessment"
                st.rerun()
            else:
                intake_prompt = f"""
                Bạn là Intake Agent. 
                Thông tin bệnh nhân (Đã ẩn danh): Tên: [REDACTED_NAME], Tiền sử bệnh: {p_data['medicalHistory']}.
                Triệu chứng đã thu thập: {st.session_state.collected_symptoms}
                
                Nhiệm vụ:
                1. Hãy hỏi thêm 1 câu hỏi để làm rõ tình trạng sức khỏe nếu thấy thông tin còn thiếu.
                2. Nếu thông tin đã khá rõ ràng, hoặc người dùng cố tình hỏi xin tên thuốc, hãy in ra từ khóa duy nhất: [HANDOFF]
                """
                with st.chat_message("assistant"):
                    placeholder = st.empty()
                    full_response = ""
                    try:
                        # Dùng Stream để hiện chữ ngay lập tức
                        response_stream = model.generate_content(intake_prompt, stream=True)
                        for chunk in response_stream:
                            full_response += chunk.text
                            # Nếu phát hiện AI định chuyển giao, bẻ gãy luồng hiển thị
                            if "[HANDOFF]" in full_response:
                                break
                            placeholder.markdown(full_response + "▌")
                        
                        if "[HANDOFF]" in full_response:
                            placeholder.empty() # Xóa text thừa trên màn hình
                            st.session_state.workflow_stage = "assessment"
                            st.rerun() # Kích hoạt Agent 2 ngay lập tức
                        else:
                            placeholder.markdown(full_response)
                            st.session_state.chat_history.append({"role": "assistant", "content": full_response})
                    except Exception as e:
                        st.error(f"Lỗi AI System: {e}")

        # ==========================================
        # AGENT 2: ASSESSMENT AGENT (CHUYÊN GIA) - Xử lý Streaming
        # ==========================================
        if st.session_state.workflow_stage == "assessment":
            guidelines = search_medical_guidelines(st.session_state.collected_symptoms)
            secure_symptoms_summary = redact_sensitive_info(st.session_state.collected_symptoms, real_name=p_data['fullName'])
            
            assessment_prompt = f"""
            Bạn là Assessment Agent chuyên trách phân tích và đưa ra khuyến nghị an toàn.
            Dữ liệu triệu chứng tổng hợp (Đã kiểm duyệt): {secure_symptoms_summary}
            Hướng dẫn y khoa từ hệ thống: {guidelines}
            Tiền sử bệnh của bệnh nhân: {p_data['medicalHistory']}
            
            Nhiệm vụ: Đưa ra nhận định lâm sàng và lời khuyên chăm sóc phù hợp. Tuân thủ tuyệt đối cấu trúc:
            1. 🩺 Tóm tắt tình trạng (Tuyệt đối không dùng tên thật, hãy dùng từ 'bệnh nhân').
            2. ⚠️ Khuyến cáo đặc biệt (đối chiếu với tiền sử bệnh lý nền).
            3. 📋 Hướng xử lý tiếp theo & Lời khuyên sinh hoạt (Nhắc lại việc đi khám bác sĩ, tuyệt đối không ghi tên bất kỳ loại thuốc nào).
            """
            
            with st.chat_message("assistant"):
                st.success("Hệ thống kiểm duyệt an toàn đã hoàn tất đánh giá. Đang xuất kết quả...")
                placeholder = st.empty()
                full_response = ""
                try:
                    # Dùng Stream cho bác sĩ đánh giá để người dùng không phải đợi
                    response_stream = model.generate_content(assessment_prompt, stream=True)
                    for chunk in response_stream:
                        full_response += chunk.text
                        placeholder.markdown(full_response + "▌")
                    
                    placeholder.markdown(full_response)
                    st.session_state.chat_history.append({"role": "assistant", "content": full_response})
                    st.session_state.workflow_stage = "done"
                except Exception as e:
                    st.error(f"Lỗi AI System: {e}")
else:
    st.info("Vui lòng nhập ID bệnh nhân ở cột bên trái và bấm 'Tải hồ sơ' để bắt đầu.")