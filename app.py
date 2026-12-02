import io
import json
import os
import pandas as pd
import streamlit as st
from google import genai

st.set_page_config(page_title="AutoPilot AI | Business Automation Agent", page_icon="🤖", layout="wide")
st.title("🤖 AutoPilot AI — 24/7 Customer Support & Lead Qualification Agent")
st.caption("Built by Vivek Kumar • AI Workflow Automation Demo for Businesses")

with st.sidebar:
    st.header("⚙️ Agent Configuration")
    api_key = st.text_input("Gemini API Key (Optional for Live AI)", type="password", help="Get free key from Google AI Studio")
    business_type = st.selectbox("Business Preset", ["Dental & Skin Clinic", "Fine-Dine Restaurant", "Real Estate Agency"])

    presets = {
        "Dental & Skin Clinic": "Clinic Name: SmileCare Dental & Skin Clinic, Amritsar. Timings: 10 AM - 8 PM (Mon-Sat). Consultation Fee: ₹500. Services: Root Canal (₹3,500), Teeth Whitening (₹4,000), Laser Skin Care (₹2,500). Doctors: Dr. Sharma (Dentist), Dr. Verma (Dermatologist).",
        "Fine-Dine Restaurant": "Restaurant: The Urban Tandoor, Ranjit Avenue. Timings: 12 PM - 11:30 PM. Specialties: Amritsari Kulcha (₹180), Butter Chicken (₹420), Dal Makhani (₹320). Offers: 15% off on family table bookings of 4+ guests. Free delivery within 5 km.",
        "Real Estate Agency": "Agency: Punjab Prime Properties. Locations: Amritsar, Jalandhar, Ludhiana. Inventory: 3BHK Flats starting ₹55 Lakhs, Commercial Shops starting ₹40 Lakhs, Residential Plots ₹35,000/sq yd. Site visits available daily 10 AM - 6 PM."
    }
    kb_text = st.text_area("Business Knowledge Base (Train AI)", value=presets[business_type], height=180)

if "messages" not in st.session_state:
    st.session_state.messages = []
if "leads_db" not in st.session_state:
    st.session_state.leads_db = [
        {"Customer": "Rohan Malhotra", "Phone": "+91 98140 22110", "Intent": "Appointment Booking", "Summary": "Root canal consultation tomorrow 5 PM", "Lead Score": "Hot 🔥"},
        {"Customer": "Simran Kaur", "Phone": "+91 98765 44321", "Intent": "Price Inquiry", "Summary": "Asked about teeth whitening package", "Lead Score": "Warm ⚡"}
    ]

col_chat, col_crm = st.columns([1.3, 1])

with col_chat:
    st.subheader("💬 Live AI Receptionist Simulator")
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_prompt = st.chat_input("Ask as a customer (e.g., 'Hi, I am Amit 9872011223, want to book tomorrow at 6 PM')...")
    if user_prompt:
        st.session_state.messages.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.markdown(user_prompt)

        reply = ""
        extracted_lead = None

        if api_key:
            try:
                client = genai.Client(api_key=api_key)
                sys_prompt = f"""You are a polite, concise AI receptionist for this business:
{kb_text}

1. Answer the customer's question accurately using ONLY the business info above.
2. If they share a name, phone number, or booking/order intent, confirm their request politely.
3. Also output a JSON block at the very end wrapped in ```json ... ``` with keys: customer_name, phone, intent, summary, lead_score ('Hot 🔥' if ready to book/buy, else 'Warm ⚡')."""
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=f"{sys_prompt}\n\nCustomer message: {user_prompt}"
                )
                raw_text = response.text
                if "```json" in raw_text:
                    parts = raw_text.split("```json")
                    reply = parts[0].strip()
                    json_str = parts[1].split("```")[0].strip()
                    extracted_lead = json.loads(json_str)
                else:
                    reply = raw_text
            except Exception as e:
                reply = f"⚠️ API Error: {e}"
        else:
            reply = f"Thank you for reaching out! Based on our {business_type} details, we have noted your query: *'{user_prompt}'*. Our team will confirm your slot/order shortly. *(Tip: Enter your free Gemini API key in the sidebar for live custom AI replies!)*"
            digits = "".join(c for c in user_prompt if c.isdigit())
            extracted_lead = {
                "customer_name": "Demo Visitor",
                "phone": digits if len(digits) >= 10 else "Captured via Chat",
                "intent": "Booking / Inquiry",
                "summary": user_prompt[:45] + ("..." if len(user_prompt) > 45 else ""),
                "lead_score": "Hot 🔥" if any(w in user_prompt.lower() for w in ["book", "appointment", "order", "visit", "price", "tomorrow"]) else "Warm ⚡"
            }

        st.session_state.messages.append({"role": "assistant", "content": reply})
        with st.chat_message("assistant"):
            st.markdown(reply)

        if extracted_lead:
            st.session_state.leads_db.insert(0, {
                "Customer": extracted_lead.get("customer_name", "Visitor"),
                "Phone": extracted_lead.get("phone", "N/A"),
                "Intent": extracted_lead.get("intent", "General"),
                "Summary": extracted_lead.get("summary", user_prompt[:40]),
                "Lead Score": extracted_lead.get("lead_score", "Warm ⚡")
            })
            st.rerun()

with col_crm:
    st.subheader("📊 Automated CRM Lead Capture")
    st.info("AI automatically extracts customer details from chat and logs them here in real time.")
    df_crm = pd.DataFrame(st.session_state.leads_db)
    st.dataframe(df_crm, use_container_width=True)

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df_crm.to_excel(writer, index=False, sheet_name="AI_Captured_Leads")
    st.download_button(
        "📥 Export Captured Leads (.xlsx)",
        data=buf.getvalue(),
        file_name="ai_qualified_leads.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

