# Spacetime Networking Deluxe UI + Terminal Backend

เวอร์ชันนี้เพิ่ม:
- backend แยกไฟล์อ่านง่าย
- terminal log สีสันแบบ realtime
- dashboard summary ใน terminal ทุก 5 วินาที
- คอมเมนต์อธิบายโค้ดแต่ละส่วนใน backend
- frontend panel สำหรับดู terminal feed ล่าสุด

## วิธีรัน backend
```powershell
cd backend
py -m pip install -r requirements.txt
py -m uvicorn main:app --reload --port 8000
```

## วิธีรัน frontend
```powershell
cd frontend
npm install
npm run dev
```

เปิด `http://localhost:5173`

## โครงสร้าง backend
- `main.py` = API + websocket + control routes
- `simulator.py` = logic หลักของ sensor / relay / ground
- `models.py` = shared dataclasses + state
- `schemas.py` = request body models
- `logger.py` = terminal logger
