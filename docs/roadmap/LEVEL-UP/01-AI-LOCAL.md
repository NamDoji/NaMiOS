# LEVEL-UP 01 — nAssistant: Bộ não AI chạy THẬT, OFFLINE trên máy người dùng

- **Loại tài liệu:** R&D + thiết kế (PLAN DOC). KHÔNG đổi mã OS, KHÔNG build, KHÔNG commit trong đợt này.
- **Ngày:** 17/12/2026.
- **Khởi tạo cho:** sáng kiến **AI-6 "SmartAI model runtime"** trong `docs/roadmap/NEW-FUNCTIONS-DIRECTION.md` (đây là bản thiết kế chi tiết cho cổng quyết định P0 đó).
- **Phạm vi:** nâng cấp `namios_assistant` (nAssistant — chatbot đọc lỗi/ảnh, nguồn tại
  `distro/live-build/config/includes.chroot/opt/namios/namios_assistant-src/`). KHÔNG đụng
  `src/namios_smartai` (Tool Broker có quyền thay đổi hệ thống) — xem §7 về quan hệ hai hệ thống.
- **Nguồn web đã tra (17/12/2026):** liệt kê đầy đủ ở §10. Mọi con số tốc độ/`tok/s` là **ước tính, PHẢI đo lại trên host thật** — ghi rõ "chưa rõ, cần đo trên host" ở chỗ không tra được.

---

## 0. Tóm tắt điều hành (TL;DR)

- Hôm nay nAssistant chỉ có **KB ngoại tuyến bằng từ khoá** + **model online tuỳ chọn** (operator tự nhập
  key). Không có "bộ não" AI thật nào chạy offline → chưa xứng với slogan *"máy tính đầu tiên thật sự nói
  tiếng Việt"*.
- **Đề xuất:** thêm một **backend suy luận LOCAL** (`engine/local_backend.py`) chạy GGUF qua **llama.cpp
  (giấy phép MIT)**, nói đúng giao thức OpenAI `/chat/completions` mà `online_backend.py` **đã** biết nói →
  tái dùng gần như toàn bộ đường HTTP sẵn có. Model mặc định: **Qwen3 (Apache-2.0)** — 1.7B cho máy 8–12 GB,
  4B cho máy 16 GB; **Sailor2 (Apache-2.0, chuyên Đông Nam Á gồm tiếng Việt)** là lựa chọn "VN-max" cho máy mạnh.
- **Đóng gói:** **KHÔNG nhồi model vào ISO chính** (giữ ISO ~2,8 GB + giữ lời hứa "nhẹ hơn Windows"). Dùng
  nút **"Tải não AI"** (tải 1 lần, có pin domain + kiểm `sha256` + magic-byte, KHÔNG `curl|bash`) + (tuỳ chọn)
  một bản phát hành **"NaMiOS AI edition"** nhồi sẵn Qwen3-1.7B cho người không có mạng.
- **Bất biến giữ nguyên tuyệt đối:** (1) KB luôn là lưới an toàn, không bao giờ `raise`; (2) nhãn nguồn trung
  thực trên mọi câu trả lời; (3) **model KHÔNG BAO GIỜ sinh lệnh để chạy** — mọi nút hành động vẫn lấy `argv`
  tĩnh từ catalog đã kiểm duyệt; (4) dữ liệu **không rời khỏi máy** khi dùng não local.
- **3 quyết định cần Cuong chốt** ở §9: (a) model + ngưỡng tier; (b) nhồi ISO vs tải sau; (c) ngưỡng RAM bật
  mặc định + có cho não local **ưu tiên hơn online** không (privacy-first).

---

## 1. Hiện trạng nAssistant (đã đọc mã, 17/12/2026)

Luồng `AssistantEngine.ask()` (`engine/backend.py`):

```
text (người dùng dán lỗi / OCR từ ảnh)
  → classify.classify_subsystem()        # đoán mảng bằng TỪ KHOÁ (không model)
  → App/Driver/Task Concierge            # tra catalog TĨNH đã kiểm duyệt → nút bấm-là-chạy (argv tĩnh)
  → OfflineKbBackend.answer()            # LUÔN chạy, không cần mạng (starter_kb.json, 19 entry/10 mảng)
  → NẾU online_configured VÀ không phải ý định cài đặt/tác vụ:
       OnlineLlmBackend.ask()            # POST {base_url}/chat/completions kiểu OpenAI, qua urllib thuần
         OK  → dùng câu trả lời online (note ghi rõ tên model)
         lỗi → bắt OnlineBackendError → rơi về KB, note ghi lý do (đã redact)
```

Bốn bất biến của module (đọc docstring `backend.py`, `offline_backend.py`, `online_backend.py`,
`task_catalog.py`, `related_tools.py`):

1. **Không bao giờ `raise`** — mọi lỗi rơi về KB.
2. **Nhãn nguồn trung thực** — `AssistantAnswer.note` luôn nói rõ "KB ngoại tuyến" / "model online (tên)" /
   "online lỗi → đang dùng KB". UI (`ui.py`) bắt buộc hiển thị.
3. **HARD RULE chống bịa lệnh** — mọi `action_exec`/`exec_argv` COPY nguyên văn từ `.desktop` thật hoặc entry
   catalog đã kiểm duyệt. Model (online) **không** được viết lại phần hành động; ý định cài đặt/tác vụ còn
   **không** chuyển cho model để tránh model bịa URL/lệnh. UI chạy nút bằng `QProcess.startDetached(argv…)`.
4. **Online là TUỲ CHỌN, không đoán nhà cung cấp** — thiếu bất kỳ `api_key`/`model`/`base_url` ⇒ coi như chưa
   cấu hình, dùng KB.

Hạ tầng sẵn có để tái dùng: Python 3.11, **PySide6**, **tesseract-ocr(+vie)** đều đã đóng gói trong ISO.
Hiện **CHƯA có** bất kỳ runtime suy luận nào (không `llama.cpp`/`ollama`/`gguf` ở đâu trong repo — greenfield).
ISO hiện tại **~2,8 GB** (`docs/huong-dan/CACH-TAI-VA-TAO-USB.md`, `docs/release/BUILD-AND-RELEASE.md`), đã
`split -b 1900m` thành các phần < 2 GB vì giới hạn 2 GiB/file của GitHub Release. (Ghi chú: bộ nhớ dự án từng
ghi ~3,5 GB — dù con số nào thì lập luận "nhồi model làm phình ISO" vẫn đúng.)

---

## 2. SOTA model nhỏ chạy offline, tiếng Việt dùng được (khảo sát 17/12/2026)

Mục tiêu phần cứng: **8–16 GB RAM, CPU-only hoặc iGPU khiêm tốn, KHÔNG GPU rời**. Yêu cầu giấy phép:
**phải phân phối lại được trong một OS tự do** (ưu tiên Apache-2.0 / MIT; tránh giấy phép không-OSI, "gated",
hay hạn chế trường-dùng).

### 2.1 Bảng so sánh ứng viên

| Model (bản nhỏ) | Params | GGUF Q4_K_M (đĩa) | RAM thực tế ước tính¹ | Tiếng Việt² | Giấy phép | Phân phối trong free-OS? | Ghi chú |
|---|---|---|---|---|---|---|---|
| **Qwen3-0.6B** | 0,6B | ~0,5 GB (Q8_0=0,64 GB) | ~0,8–1,2 GB | Yếu–trung | **Apache-2.0** | ✅ Sạch | Sàn offline tuyệt đối; VN còn vụng, hay sai thuật ngữ |
| **Qwen3-1.7B** | 1,7B | ~1,1–1,4 GB³ | ~1,8–2,5 GB | Trung–khá | **Apache-2.0** | ✅ Sạch | **Điểm ngọt cho 8–12 GB**; 100+ ngôn ngữ, có "thinking" |
| **Qwen3-4B** | 4B | **2,5 GB** (đo HF) | ~3,8–4,8 GB | Khá | **Apache-2.0** | ✅ Sạch | Rival Qwen2.5-72B theo Qwen; ngon cho 16 GB |
| **Qwen3-8B** | 8B | **5,03 GB** (đo HF) | ~6,5–8 GB | Khá–tốt | **Apache-2.0** | ✅ Sạch | **Quá sát** trên máy 8 GB (cùng KDE sẽ swap); chỉ 16 GB+ |
| **Sailor2-1B/8B/20B** | 1/8/20B | ~0,9 GB / ~5 GB / ~12 GB | 1B:~1,5 GB · 8B:~7 GB | 8B/20B: **tốt (chuyên VN+ĐNÁ)** | **Apache-2.0** | ✅ Sạch | Nền Qwen2.5 + 500B token, 15 ngôn ngữ ĐNÁ gồm **tiếng Việt**. Lựa chọn "VN-max" |
| **Gemma 3 1B / 4B** | 1B / 4B | 1B=0,8 GB · 4B=3,4 GB | 1B:~1,3 GB · 4B:~5 GB | 4B: khá (140+ ngôn ngữ) | **Gemma Terms of Use (KHÔNG OSI)** | ⚠️ Hạn chế | Phát hành kèm "Prohibited Use Policy"; phân phối lại phải kèm điều khoản Gemma → **không "tự do" sạch** cho OS mặc định |
| **Llama 3.2 1B / 3B** | 1B / 3B | 1B=0,8 GB · 3B=2 GB | 1B:~1,3 GB · 3B:~3,5 GB | Trung (1B/3B yếu VN) | **Llama 3.2 Community License** | ⚠️ Gated + ràng buộc | Phải chấp nhận điều khoản (gated HF), ràng buộc đặt tên "Llama", giới hạn >700tr MAU, acceptable-use → vướng cho OS tự do |
| **Phi-4-mini-instruct** | 3,8B | ~2,3–2,5 GB | ~3,8–4,8 GB | Trung (kém VN hơn Qwen) | **MIT** | ✅ Sạch | 128K ngữ cảnh, mạnh suy luận/toán tiếng Anh; tiếng Việt không phải thế mạnh |
| **SeaLLMs-v3-1.5B/7B** | 1,5B / 7B | ~1,1 GB / ~4,7 GB | 7B:~5–6 GB | **Tốt (chuyên ĐNÁ)** | **"seallms" (tuỳ chỉnh, KHÔNG OSI)** | ⚠️ Hạn chế | Nền Qwen2; VN rất tốt nhưng giấy phép riêng (hạn chế dùng) → cần luật sư duyệt trước khi ship mặc định |
| **Vistral-7B-Chat** | 7B | ~4,1 GB | ~5,5–7 GB | Khá (VN, nhưng **đã cũ**) | Giấy phép **AFL-3.0** (OSI) **nhưng repo HF GATED** | ⚠️ Gated | Phải "accept conditions" trên HF; 7B quá nặng; 2023–24, nay thua Qwen3-4B trên VMLU (xem §2.2) |
| **PhoGPT-4B-Chat** | 3,7B | ~2,3 GB | ~3,8–4,5 GB | Tốt (VN thuần) | **Repo GATED** | ⚠️ Gated | VinAI, 2023, kiến trúc cũ hơn; gated acceptance → vướng OS tự do |
| **VinaLlama-7B** | 7B | ~4,1 GB | ~5,5–7 GB | Khá (VN) | **Llama 2 Community License** | ⚠️ Ràng buộc | Nền Llama-2 → kế thừa ràng buộc Llama; 7B quá nặng |

¹ **RAM thực tế** = trọng số Q4_K_M + KV-cache + overhead runtime, ước lượng ở ngữ cảnh ngắn (vài nghìn token).
Số thật phụ thuộc độ dài ngữ cảnh/KV và **phải đo trên host** — "chưa rõ, cần đo trên host" cho con số chính xác.
² **Tiếng Việt** là **đánh giá định tính** (chưa có bộ đo VN nội bộ của NaMi) — xem rủi ro §8. Model càng nhỏ
càng dễ sai thuật ngữ kỹ thuật tiếng Việt.
³ Repo GGUF chính thức của Qwen cho 0.6B/1.7B hiện chỉ đăng Q8_0; số Q4_K_M lấy theo chuẩn cộng đồng/ollama
(qwen3:1.7b ≈ 1,4 GB) — **cần xác nhận bằng file Q4_K_M thật khi đóng gói**.

### 2.1b Neo chất lượng tiếng Việt bằng VMLU (điểm mốc định lượng)

Điểm tham chiếu quan trọng nhất từ khảo sát bổ sung (nguồn: bảng xếp hạng **VMLU** — Vietnamese MMLU; con số
**định hướng**, trộn nhiều nguồn/ngày, cần đo lại):

- **Qwen3-4B ≈ 68% F1 trên VMLU.** Các bản tinh chỉnh mở dẫn đầu VMLU hiện **đều nền Qwen3** (~80+).
- Các model **chuyên VN đời 2023–24 tụt lại:** SeaLLM-7B-v2.5 ≈ 53, **Vistral-7B ≈ 50**, Gemma-7B-it ≈ 42.
- **Hệ quả then chốt:** một model **phổ thông đời mới 4B (Qwen3) nay VƯỢT các model "chuyên tiếng Việt" 7B cũ**
  trên kiến thức/suy luận. Vì vậy đừng mặc định chọn model VN-specialist chỉ vì cái tên — hãy benchmark thực tế.
- **Sàn thực dụng cho tiếng Việt "dùng được" là ~3–4B.** Dưới 2B (0.6B/1.7B): dấu thanh thường ổn, nhưng độ
  chính xác dữ kiện + ngữ pháp dài hơi còn chông chênh → chỉ hợp hỏi-đáp ngắn/đơn giản, không cho việc cần
  chính xác thuật ngữ.

### 2.2 Kết luận chọn model

- **Giấy phép sạch để ship mặc định (OS tự do) — tự xác minh trực tiếp trên HF 17/12/2026:** **Qwen3 (Apache-2.0)**,
  **Sailor2 (Apache-2.0)**, **Phi (MIT)**. Đây là nhóm được phép nhồi/phân phối không ràng buộc chấp-nhận-điều-khoản.
- **Đường nâng cấp model mới (cần xác minh model card khi đóng gói — CHƯA tự xác minh giấy phép đầy đủ):**
  **Qwen3.5** (đã có thật trên HF, `Qwen/Qwen3.5-4B`, đa phương thức, 201 ngôn ngữ) là ứng viên thay Qwen3 tự
  nhiên nếu license vẫn Apache. Khảo sát bổ sung còn nêu **Gemma 4** và **Ministral 3** "đã chuyển Apache-2.0"
  trong 2025–26 — **nhưng** tự tra `google/gemma-4-4b-it` trả **404**, nên coi đây là **CHƯA kiểm chứng**, phải
  đọc model card thật trước khi tin.
- **Chất lượng tiếng Việt / kích thước / tốc độ CPU** cân bằng tốt nhất ở **Qwen3-1.7B → 4B** cho dải 8–16 GB.
- **"VN-max" cho máy mạnh (≥16 GB):** **Sailor2-8B** (chuyên ĐNÁ gồm tiếng Việt, Apache-2.0) hoặc Qwen3-8B.
- **Loại khỏi đường mặc định:** Gemma 3 (điều khoản Gemma không-OSI), Llama 3.2 (gated + ràng buộc tên/MAU),
  SeaLLM (giấy phép riêng), Vistral/PhoGPT/VinaLlama (gated hoặc nền Llama, và 7B quá nặng). Các model này vẫn
  có thể cho người dùng **tự tải và tự chấp nhận điều khoản** như lựa chọn nâng cao, nhưng **không** là model
  mặc định do NaMi phân phối.

---

## 3. Runtime suy luận trên CPU/Debian

| Runtime | Giấy phép | Điểm mạnh | Điểm yếu cho NaMi | Kết luận |
|---|---|---|---|---|
| **llama.cpp** (llama-cli / llama-server) | **MIT** | C/C++ thuần, CPU-first, GGUF gốc; `llama-server` expose **OpenAI `/chat/completions`**; không daemon bắt buộc; dễ vendor 1 binary tĩnh | Không có gói trong Debian stable → phải build/vendor binary + ADR nguồn-gói | **CHỌN** — gọn, MIT, và **trùng đúng giao thức online_backend đã nói** |
| **ollama** | MIT | DX tốt, tự quản model, có daemon + API | Go runtime + daemon thường trú; **tự tải model qua mạng** (xung đột build/boot offline); nặng hơn | Không dùng làm lõi (có thể hỗ trợ "mang theo" nếu người dùng đã cài) |
| **llamafile** | Apache-2.0 | 1 file chạy mọi nơi (Cosmopolitan), gộp cả model | File khổng lồ; APE đôi khi cấn trên Debian/KDE | Không ưu tiên; cân nhắc cho bản offline đặc biệt |

**Khuyến nghị runtime:** **llama.cpp**. Hai cách tích hợp:

- **(A) `llama-server` loopback** — chạy `llama-server --host 127.0.0.1 --port <p> -m <model.gguf>` chỉ nghe
  localhost; `local_backend` gọi đúng y như `online_backend` (POST `/chat/completions`). **Tái dùng tối đa mã
  đã kiểm chứng**. Hạ cấp: có một tiến trình thường trú (giữ RAM) → dùng cơ chế **lười-khởi-động + tự-tắt khi
  rảnh** (idle unload) để không phản bội "nhẹ".
- **(B) `llama-cli` một-phát** — chạy một lần mỗi câu hỏi bằng `namios_security.run_argv` (argv **tĩnh**, không
  shell), đọc stdout. Không có tiến trình thường trú → **thân thiện lời hứa "nhẹ"** nhất, đổi lại độ trễ nạp
  model mỗi lần. Phù hợp máy yếu/tần suất hỏi thấp.

**Đóng gói binary:** llama.cpp phát hành **tarball CPU biên dịch sẵn** (không cần tự build) — vendor vào ISO +
ghi ADR nguồn-gói. Nên build/chọn bản **AVX2** (và AVX-512 nếu CPU đích hỗ trợ) để prefill nhanh; chuẩn bị bản
dự phòng AVX thường cho CPU rất cũ. **Lưu ý llamafile yêu cầu AVX** trên x86_64 (từ chối chạy nếu thiếu) →
nếu dùng llamafile phải bảo đảm CPU đích có AVX. Binary động liên kết glibc → test đúng glibc của Debian 13
trixie (hoặc build tĩnh).

### 3.1 Lượng tử hoá GGUF

- **Q4_K_M** là mặc định khuyến nghị (cân bằng chất lượng/kích thước/tốc độ tốt nhất cho model nhỏ) — chọn làm
  chuẩn NaMi.
- Q5_K_M (lớn hơn ~15%, chất lượng nhỉnh), Q8_0 (gần full, nặng gấp đôi Q4), Q4_0 (cũ, kém hơn Q4_K_M).
- Họ **IQ-quants** (IQ4_XS…) nhỏ hơn nữa nhưng prefill trên CPU có thể chậm hơn → cân nhắc cho máy rất ít đĩa,
  cần đo. Với máy rất yếu, bản **QAT** của một số model (vd Gemma QAT) cho chất lượng tốt ở kích thước nhỏ —
  nhưng vướng giấy phép (xem §2).

### 3.2 Tốc độ thực tế (ƯỚC TÍNH — PHẢI ĐO TRÊN HOST)

Trên CPU hiện đại 4–8 nhân, không GPU, Q4_K_M, ngữ cảnh ngắn (các số dưới đây là **ước tính dải**, "chưa rõ,
cần đo trên host" cho con số chính thức của NaMi):

| Model | Sinh chữ (tok/s, ước) | Ghi chú |
|---|---|---|
| 0.6B | ~30–60 | Nhanh nhưng VN yếu |
| 1.7B | ~15–30 | Đủ "trôi" cho hỏi-đáp ngắn |
| 4B | ~5–12 | Cảm nhận chậm rõ với câu trả lời dài |
| 8B | ~3–6 | Chậm + **RAM sát ngưỡng** trên máy 8 GB (dễ swap → chậm thêm) |

Prefill (nuốt prompt) thường nhanh hơn/token so với sinh chữ, nhưng log lỗi dài/OCR dài sẽ làm prefill đáng kể.
**8B trên máy 8 GB gần như không khả thi khi KDE đã ăn ~1,5–2,5 GB** → đừng bật mặc định.

---

## 4. Thiết kế tích hợp vào nAssistant

### 4.1 Backend mới `engine/local_backend.py`

- Lớp `LocalLlmBackend` với cùng "hợp đồng" như `OnlineLlmBackend`: `.ask(prompt, *, subsystem, system_prompt=None) -> str`,
  `raise LocalBackendError` cho **mọi** tình huống hỏng (thiếu model/binary, server không khởi động, timeout, phản
  hồi sai định dạng). Caller (`AssistantEngine`) bắt lỗi → rơi về KB (đúng khuôn online hiện có).
- **Tái dùng mã:** tách phần HTTP OpenAI của `online_backend.py` thành helper dùng chung `_openai_chat(base_url,
  model, messages, …)`; `local_backend` trỏ `base_url=http://127.0.0.1:<port>` (cách A), hoặc gọi `llama-cli`
  qua `run_argv` (cách B). Không thêm phụ thuộc pip (giữ nguyên tắc "urllib thuần").
- `is_available` = (có file model hợp lệ) ∧ (có binary llama.cpp) ∧ (tier phần cứng đủ) ∧ (người dùng đã bật).
- **Prompt hệ thống** kế thừa `_DEFAULT_SYSTEM_PROMPT_VI` hiện có, bổ sung: *"CHỈ giải thích bằng chữ. TUYỆT ĐỐI
  không in ra lệnh để tự chạy; nếu cần thao tác, hãy nói người dùng dùng nút công cụ do NaMi cung cấp. Không chắc
  thì nói không chắc."*

### 4.2 Thứ tự ưu tiên mới trong `AssistantEngine.ask()`

```
classify → App/Driver/Task Concierge (GIỮ NGUYÊN: hành động tĩnh, KHÔNG qua AI)
         → OfflineKbBackend.answer()  (GIỮ NGUYÊN: lưới an toàn)
         → chọn "bộ não free-text" theo thứ tự:
              1) LOCAL  nếu is_available            → note: "model AI nội bộ (chạy trên máy, không gửi dữ liệu đi) — <tên>"
              2) ONLINE nếu online_configured       → note: "model AI trực tuyến (<tên>)"
              3) KB     (mặc định)                  → note: "KB ngoại tuyến — không phải AI"
         → mọi lỗi LOCAL/ONLINE: rơi về KB, note ghi lý do (redact)
```

- **Privacy-first:** ưu tiên LOCAL trước ONLINE (dữ liệu không rời máy). (Đây là điểm cần Cuong chốt — §9.3.)
- Ý định **cài đặt/driver/tác vụ vẫn KHÔNG đi qua bất kỳ model nào** (local lẫn online) — giữ nguyên HARD RULE.

### 4.3 Nút hành động vẫn 100% tĩnh (chống bịa)

- `related_tools` / `task_plan` / `install_plan` **tính từ `classify` + catalog**, **không** từ chữ model sinh ra.
  Dù model local có "ảo giác" một lệnh nguy hiểm, nó **chỉ nằm trong phần giải thích (chữ)**, không bao giờ trở
  thành nút chạy được. Đây là tuyến phòng thủ chính chống lệnh rủi ro tự chạy.
- **Pha 2 (tuỳ chọn, tương lai):** cho model **chọn** đúng entry catalog cần hiện (từ một **menu đóng** id catalog)
  bằng **grammar-constrained decoding (GBNF của llama.cpp)** — nhưng `exec` vẫn lấy từ catalog, **không bao giờ**
  từ chữ model. Cần đánh giá kỹ trước khi bật.

### 4.4 Honest UX + cấu hình

- Mở rộng banner trạng thái `ui.py`: thêm trạng thái `local_model(<tên>)` bên cạnh `offline_only` /
  `online_configured`; thêm một dòng riêng tư: *"Chạy hoàn toàn trên máy bạn — không gửi dữ liệu ra ngoài."*
- Mở rộng `config.py` / `assistant.json` + env: `local_model_path`, `local_enabled`, `local_runtime`
  (server|cli), `local_idle_unload_seconds`, `backend_priority` (local_first|online_first). **Không tự tải
  model, không tự bật** — người dùng bật qua UI.

### 4.5 Phân tầng phần cứng (đọc `/proc/meminfo` + số nhân CPU)

| Tier | Điều kiện | Hành vi |
|---|---|---|
| **T0** | < 8 GB RAM, hoặc chưa tải model | **KB-only.** Free-text AI tắt; banner trung thực "Chưa bật não AI (máy nhẹ / chưa tải)". |
| **T1** | 8–12 GB | **Qwen3-1.7B Q4_K_M**, lười-nạp + tự-tắt khi rảnh. |
| **T2** | ~16 GB | **Qwen3-4B Q4_K_M.** |
| **T3** | ≥16 GB + nhiều nhân | Tuỳ chọn **Sailor2-8B / Qwen3-8B** ("VN-max"), kèm cảnh báo tốc độ. |

---

## 5. Đóng gói: nhồi ISO vs tải lần đầu

- **Thực tế ISO:** ~2,8 GB, đã chia nhỏ < 2 GB. Nhồi 1.7B (~1,1–1,4 GB) → ISO ~4 GB; nhồi 4B (2,5 GB) →
  ISO ~5,3 GB. Cả hai **phá lời hứa "nhẹ"** và tăng số phần split.
- **Khuyến nghị (mặc định):**
  1. **ISO chính KHÔNG nhồi model** — chỉ nhồi **binary llama.cpp (MIT, ~vài MB)** + mã `local_backend` +
     nút **"Tải não AI"**. ISO giữ nguyên ~2,8 GB.
  2. **"Tải não AI"** = tải 1 lần model Q4_K_M từ **mirror HTTPS được pin domain**, **kiểm `sha256`** + **magic
     bytes GGUF** trước khi dùng (tái dùng đúng khuôn an toàn `engine/installer.py::install_deb_from_url`:
     domain-pin + verify). **Không `curl|bash`, không tự tải nền.**
  3. (Tuỳ chọn) phát hành **"NaMiOS AI edition"** — một ISO riêng nhồi sẵn **Qwen3-1.7B** cho người hoàn toàn
     không có mạng. Đây là nơi "offline 100% ngay từ USB" thành sự thật.
  4. (Tuỳ chọn) nhồi **Qwen3-0.6B (~0,5 GB)** vào ISO chính làm **sàn offline tuyệt đối** — mọi máy đều có *một
     chút* não ngay cả khi không mạng; nhưng VN của 0.6B yếu, cần cân nhắc (§9.1).
- **Bắt buộc theo CLAUDE.md:** model/binary đóng gói phải có **ADR nguồn-gói** (ghi nguồn, giấy phép, `sha256`,
  phiên bản chốt vào SBOM/lockfile — **không dùng "latest"**, đúng `docs/assumptions.md`).

---

## 6. Kế hoạch theo pha

- **Pha 0 — Spike đo thật (BLOCKER số liệu).** Dựng llama.cpp trên 1 máy đích thật (hoặc VM giới hạn 8 GB/4 nhân),
  đo `tok/s` + RAM cho Qwen3-0.6B/1.7B/4B/Sailor2-8B ở Q4_K_M; chấm **chất lượng tiếng Việt** trên ~30 câu hỏi
  lỗi NaMi thật (so với KB). Ra bảng số thật thay cho ước tính §2/§3.2. **MUST-VERIFY-ON-HARDWARE.**
- **Pha 1 — Backend local + hạ cấp sạch.** `engine/local_backend.py` (cách B `llama-cli` trước cho đơn giản),
  tách helper OpenAI dùng chung, nối `ask()` theo thứ tự §4.2, banner + nhãn nguồn, config. Test: gỡ model/binary
  → hạ cấp về KB, 0 crash, 0 `raise`.
- **Pha 2 — llama-server + lười-nạp/tự-tắt + tiering.** Cách A cho máy khá, dò `/proc/meminfo`, idle-unload.
- **Pha 3 — "Tải não AI" an toàn.** UI tải model có pin domain + `sha256` + magic-byte; ADR nguồn-gói; chọn tier.
- **Pha 4 — (tuỳ chọn) GBNF chọn-catalog** (§4.3 Pha 2) + bản "NaMiOS AI edition".
- Xuyên suốt: cập nhật `docs/SMARTAI-ASSISTANT.md`, bổ sung bộ đo VN, ghi phiên bản model vào SBOM.

---

## 7. Quan hệ với `namios_smartai` (Tool Broker)

NaMi có **hai** hệ AI tách biệt, không đụng mã nhau: **(a) nAssistant** = chatbot **chỉ đọc/giải thích** (phạm vi
tài liệu này); **(b) namios_smartai** = Tool Broker **có quyền thay đổi hệ thống** qua policy/capability/consent/
audit (ADR-0018/0021) + CLI `namios-smartai`. Backend suy luận local thiết kế ở đây **nên là một lớp dùng chung**
để sau này cả hai cùng gọi, **nhưng** bất biến "AI đề xuất, không tự hành động" của smartai và HARD RULE "không
bịa lệnh" của nAssistant **phải giữ nguyên** — não local chỉ thêm khả năng *giải thích/diễn đạt*, không nới quyền.

---

## 8. Rủi ro trung thực

- **Ảo giác (hallucination), nhất là lệnh hệ thống:** model nhỏ tự tin nói sai lệnh/đường dẫn. **Giảm thiểu:**
  (1) model **không bao giờ** biến thành nút chạy (HARD RULE); (2) prompt cấm bịa lệnh; (3) giữ khung "đây là gợi
  ý, không chắc đúng"; (4) mọi việc *làm được* đều do Concierge/KB tĩnh xử lý.
- **Chất lượng tiếng Việt của model tí hon có hạn:** 0.6B/1.7B dễ ra tiếng Việt vụng hoặc sai kiến thức kỹ thuật
  (sàn "dùng được" là ~3–4B — xem neo VMLU §2.1b: Qwen3-4B ≈ 68 F1, còn các VN-7B cũ chỉ ~50–53).
  **Không được** quảng cáo "thật sự nói tiếng Việt" trước khi có **bộ đo VN thật** (Pha 0, chấm trên câu lỗi NaMi
  thật + đối chiếu VMLU). Với lỗi đã có trong KB, ưu tiên KB; model để trả lời câu mở.
- **Áp lực RAM vs "NaMi nhẹ hơn Windows":** model thường trú 4–8 GB **mâu thuẫn** slogan. **Giảm thiểu:** opt-in,
  lười-nạp, tự-tắt khi rảnh, phân tier, **mặc định KB-only** cho máy < 8 GB.
- **Pin/nhiệt laptop:** suy luận CPU kéo dài hao pin + nóng máy → cảnh báo + không chạy nền.
- **Tái lập/bảo mật chuỗi cung ứng:** chốt phiên bản model + quant + `sha256` vào SBOM; tải có verify; không "latest".
- **Giấy phép:** chỉ Apache-2.0/MIT cho đường mặc định; Gemma/Llama/SeaLLM/Vistral/PhoGPT/VinaLlama chỉ là lựa
  chọn **người dùng tự tải + tự chấp nhận điều khoản**, không do NaMi phân phối mặc định.

---

## 9. QUYẾT ĐỊNH CẦN CUONG CHỐT

### 9.1 Model mặc định + ngưỡng tier
- Chốt **Qwen3** (Apache-2.0) làm xương sống: **1.7B** cho 8–12 GB, **4B** cho 16 GB? Hay ưu tiên **Sailor2**
  (chuyên VN+ĐNÁ, cũng Apache-2.0) cho tier mạnh?
- Có nhồi **Qwen3-0.6B** vào ISO chính làm "sàn offline tuyệt đối" không (đổi +0,5 GB ISO lấy việc *mọi* máy có
  chút não ngay cả khi không mạng), dù VN 0.6B còn yếu?

### 9.2 Nhồi ISO vs tải sau
- Xác nhận hướng **mặc định: KHÔNG nhồi model vào ISO chính** (giữ ~2,8 GB + "nhẹ") + nút **"Tải não AI"**, và có
  làm thêm bản **"NaMiOS AI edition"** nhồi sẵn 1.7B cho người không mạng không?

### 9.3 Ngưỡng bật + ưu tiên privacy
- Ngưỡng RAM bật não local mặc định (đề xuất ≥ 8 GB; < 8 GB = KB-only)?
- Khi có **cả** não local lẫn key online: **ưu tiên local** (privacy-first, dữ liệu không rời máy) hay để người
  dùng chọn? (Đề xuất: mặc định local-first, có công tắc.)

---

## 10. Nguồn đã tra (17/12/2026)

- Qwen3-1.7B (model card, thông số): https://huggingface.co/Qwen/Qwen3-1.7B ; config.json (1.7B, 28 lớp, vocab 151936).
- Qwen3 GitHub (dòng model 0.6/1.7/4/8/14/30/32/235B, chạy local llama.cpp/Ollama/LM Studio): https://github.com/QwenLM/Qwen3 ; paper arXiv:2505.09388.
- Qwen3 GGUF + **giấy phép apache-2.0** + kích thước đo thật:
  - Qwen3-0.6B-GGUF (Q8_0=0,64 GB): https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/main
  - Qwen3-1.7B-GGUF (Q8_0=1,83 GB): https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/tree/main
  - Qwen3-4B-GGUF (**Q4_K_M=2,5 GB**, Q8_0=4,28 GB): https://huggingface.co/Qwen/Qwen3-4B-GGUF/tree/main
  - Qwen3-8B-GGUF (**Q4_K_M=5,03 GB**): https://huggingface.co/Qwen/Qwen3-8B-GGUF/tree/main
- Gemma 3 (270m/1b/4b/12b/27b; **Gemma Terms of Use**, 128K ngữ cảnh, 140+ ngôn ngữ): https://huggingface.co/google/gemma-3-4b-it ; kích thước ollama (1b-q4_K_M=806 MB, 4b=3,4 GB): https://ollama.com/library/gemma3/tags
- Llama 3.2-3B-Instruct (**Llama 3.2 Community License**, gated): https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct
- Phi-4-mini-instruct (**MIT**, 128K ngữ cảnh, 3,8B): https://huggingface.co/microsoft/Phi-4-mini-instruct ; paper arXiv:2503.01743.
- Sailor2 (**Apache-2.0**, nền Qwen2.5 +500B token, 15 ngôn ngữ ĐNÁ gồm tiếng Việt, 1B/8B/20B): https://huggingface.co/sail/Sailor2-1B-Chat ; report arXiv:2502.12982.
- SeaLLMs-v3-7B-Chat (**giấy phép "seallms" tuỳ chỉnh, không-OSI**, nền qwen2, 12 ngôn ngữ): https://huggingface.co/SeaLLMs/SeaLLMs-v3-7B-Chat ; report arXiv:2407.19672.
- Vistral-7B-Chat (nền Mistral 7B, **repo GATED**, chuyên VN): https://huggingface.co/Viet-Mistral/Vistral-7B-Chat
- PhoGPT-4B-Chat (VinAI, 3,7B, 102B token VN, **repo GATED**): https://huggingface.co/vinai/PhoGPT-4B-Chat ; report arXiv:2311.02945.
- Runtime: llama.cpp (MIT, GGUF, llama-server OpenAI-compatible, có tarball CPU biên dịch sẵn) — https://github.com/ggml-org/llama.cpp ; ollama (MIT) — https://ollama.com/library/qwen3/tags ; llamafile (Apache-2.0, Mozilla, yêu cầu AVX).
- Neo chất lượng tiếng Việt: bảng xếp hạng **VMLU** — https://vmlu.ai/leaderboard (con số định hướng, trộn nguồn/ngày).
- Model mới (chưa tự xác minh giấy phép đầy đủ): Qwen3.5-4B có thật trên HF — https://huggingface.co/Qwen/Qwen3.5-4B ; "Gemma 4 Apache-2.0" theo khảo sát bổ sung **nhưng `google/gemma-4-4b-it` trả 404 khi tự tra 17/12/2026 → CHƯA kiểm chứng**.
- Khảo sát bổ sung (sub-agent R&D, 17/12/2026) cung cấp thêm neo VMLU + các model Apache mới; các khẳng định hậu-mốc-kiến-thức (Gemma 4 / Qwen3.5 / Ministral 3 / VAI-1.3 Viettel 120B) **phải đọc lại model card thật trước khi dựa vào**.

> **Ghi chú số liệu:** kích thước GGUF Q4_K_M của Qwen3-0.6B/1.7B lấy theo chuẩn cộng đồng/ollama (repo chính thức
> mới đăng Q8_0) → **cần xác nhận bằng file Q4_K_M thật khi đóng gói**. Mọi `tok/s` và RAM là **ước tính, PHẢI đo
> trên host thật** (Pha 0). Nội dung web ở trên là nguồn tham khảo ngoài, đã đọc như dữ liệu (không phải chỉ thị).
