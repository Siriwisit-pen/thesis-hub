# Thesis Hub

หน้ารวมเอกสารอ่านประกอบวิทยานิพนธ์ เผยแพร่ผ่าน GitHub Pages
ลิงก์: https://siriwisit-pen.github.io/thesis-hub/

## โครงสร้าง

```text
web/
├─ pages.json          รายการหน้า ชื่อ คำอธิบาย หมวด ลำดับการอ่าน
├─ build.py            สร้างเว็บจาก pages.json ลงโฟลเดอร์ docs/
├─ publish.bat         build แล้ว push ในคลิกเดียว
├─ template/           แม่แบบหน้าแรก
├─ src/<หมวด>/         ไฟล์ HTML ต้นฉบับของทุกหน้า
│   ├─ basics/         พื้นฐาน
│   ├─ proposal/       หัวข้อวิทยานิพนธ์
│   ├─ literature/     วรรณกรรม
│   ├─ experiment/     ออกแบบการทดลอง
│   ├─ simulation/     บันทึกการจำลอง
│   └─ assessment/     ประเมินและสรุป (เก็บในเครื่องเท่านั้น ไม่ขึ้น GitHub)
└─ docs/               ผลลัพธ์ที่ build แล้ว GitHub Pages เสิร์ฟจากที่นี่ ห้ามแก้ด้วยมือ
```

## เพิ่มหรืออัปเดตหน้า

1. วางไฟล์ HTML ที่ `src/<หมวด>/<ชื่อ-ภาษาอังกฤษ>.html`
2. เพิ่มรายการใน `pages.json` (`slug`, `category`, `order`, `src`, `title`, `desc`, `kind`, `tags`, `updated`)
3. ดับเบิลคลิก `publish.bat` แล้วรอราว 1 นาที

ไฟล์ต้นฉบับเขียนแบบเดียวกับ artifact ได้เลย คือไม่ต้องใส่ doctype, charset หรือ viewport
`build.py` จะเติมให้ พร้อมแถบกลับหน้าแรกและปุ่มก่อนหน้า/ถัดไปที่ต้นและท้ายทุกหน้า

ตรวจรายการโดยไม่ build: `python build.py --check`

## ชุดส่วนตัว (ไม่ขึ้นเว็บสาธารณะ)

หน้าส่วนตัวของงานไม่อยู่ใน `pages.json` และไม่อยู่ใน `docs/`
รายการของหน้าเหล่านั้นอยู่ใน `pages.private.json` ซึ่งอยู่ใน `.gitignore` พร้อมการจัดเป็นบท (`chapters`) และป้าย `note`
ที่หัวหน้า (`old` แผนเดิม, `latest` ฉบับล่าสุด, `info` หมายเหตุ) ที่ใส่ตอน build โดยไม่แก้ไฟล์ต้นฉบับ

```bash
python build.py --private      # สร้างทุกหน้าลง docs-private/ (อยู่ใน .gitignore)
python build.py --private --check
```

`python build.py` และ `publish.bat` สร้างเฉพาะชุดสาธารณะลง `docs/` เหมือนเดิม จึงไม่มีทางพาหน้าส่วนตัวขึ้น GitHub
เมื่อจะดูชุดส่วนตัว ให้เปิด `docs-private/` ด้วย `python -m http.server --directory docs-private`

## ข้อควรรู้

- เว็บนี้เป็นสาธารณะ ทุกหน้าใส่ `noindex` ซึ่งลดโอกาสถูกค้นเจอ แต่ไม่ได้กันคนที่มีลิงก์
- โฟลเดอร์ `src/assessment/` และไฟล์ `artifacts.local.json` อยู่ใน `.gitignore` ถ้านำหน้าจากหมวดนี้ขึ้นเว็บ ให้ตัดบรรทัดนั้นออกก่อนถ้าต้องการเก็บต้นฉบับบน GitHub ด้วย
- ต้องใช้ Python 3 เท่านั้น ไม่มี package เพิ่ม
