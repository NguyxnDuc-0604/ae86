# 🎖️ WarRemnantsVoice — Hệ Thống Thuyết Minh Tự Động Đa Ngôn Ngữ
### Bảo Tàng Chứng Tích Chiến Tranh TP. Hồ Chí Minh (Theo Chuẩn PRD v1.0)

> **CƠ CHẾ HOẠT ĐỘNG CHUẨN PRD:**  
> Khách tham quan (Visitor) **KHÔNG CẦN CÀI APP**, **KHÔNG CẦN ĐĂNG KÝ TÀI KHOẢN**.  
> Chỉ cần mở **Ứng dụng Camera thông thường của điện thoại (iPhone / Android) hoặc ứng dụng Zalo**, quét mã QR dán trên tủ kính hoặc biển giới thiệu hiện vật. Trình duyệt điện thoại sẽ tự động mở trang thuyết minh đa ngôn ngữ, phát âm thanh và hiển thị phụ đề chạy đồng bộ theo lời đọc.

---

## 🚀 1. HƯỚNG DẪN KHỞI ĐỘNG HỆ THỐNG

Bạn chỉ cần chạy 2 file script `.bat` có sẵn:

**Điều kiện:** Máy có Python 3, Node.js/npm, SQL Server Express và ODBC Driver 18 for SQL Server. Backend dùng môi trường Python riêng tại `.venv`; frontend cài thư viện bằng `npm ci`. Cơ sở dữ liệu chạy trên **Microsoft SQL Server**, quản lý bằng **SQL Server Management Studio (SSMS)**.

### Kết nối database bằng SSMS

Trên máy hiện tại, nhập **Server name: `.\SQLEXPRESS`**, chọn **Windows Authentication**, rồi mở **Databases → WarRemnantsVoice → Tables**. Database đã được tạo và nhập dữ liệu hiện có.

Trên máy mới, sao chép `.env.example` thành `.env`, sửa `SQLSERVER_SERVER` cho đúng tên instance, rồi chạy **`setup_sqlserver.bat`** một lần. Script tạo database và 8 bảng, nạp dữ liệu mẫu; không xóa database đã có. Sau đó chạy hai file backend/frontend như hướng dẫn bên dưới. Nếu muốn xem hoặc tạo bảng thủ công trong SSMS, mở [database/create_sqlserver.sql](database/create_sqlserver.sql).

Việc chuyển dữ liệu cũ chỉ thực hiện một lần bằng `setup_sqlserver.py --import-sqlite <file-cu> --seed`. Script sao lưu nguồn trong `database/backups/`, gộp bản dịch trùng và chỉ nhập vào database đích trống. Ứng dụng không dùng file SQLite để chạy nữa; file cũ được giữ làm bản sao lưu.

Giữ cả hai cửa sổ terminal mở trong khi sử dụng. Mở trang chính tại **http://localhost:5173/**. Khi muốn dừng, nhấn `Ctrl+C` trong từng cửa sổ. Tính năng dịch và tạo giọng đọc cần kết nối Internet.

Sau khi cập nhật thư viện hoặc mã dịch/giọng đọc, dừng rồi mở lại backend và tải lại trang bằng `Ctrl+F5`. Bản dịch mẫu có sẵn được dùng trước; với nội dung hoặc ngôn ngữ chưa có bản dịch, nếu dịch vụ dịch hết hạn mức thì hệ thống báo lỗi, không lấy tiếng Việt cho giọng nước ngoài đọc. File âm thanh của luồng mới có tên chứa `_tts3` để tránh dùng lại bản lỗi cũ.

Để kiểm tra các ngôn ngữ bằng câu chào mẫu công khai, mở Terminal tại thư mục dự án:

```powershell
cd services\ai-pipeline-service
..\..\.venv\Scripts\python.exe -m unittest test_languages -v
..\..\.venv\Scripts\python.exe check_languages.py
```

Lệnh cuối cần Internet và kiểm tra cả dịch lẫn tạo MP3. Thêm `--voices-only` để kiểm tra riêng giọng đọc bằng câu mẫu có sẵn đúng từng ngôn ngữ; thêm `--retry-failed` để chỉ thử lại các mục chưa đạt. Báo cáo JSON và MP3 nằm trong `services/ai-pipeline-service/output/language-check/`.

### Giọng Lào dự phòng chạy cục bộ

Nếu cả hai giọng Lào trực tuyến không tạo được bài đọc, backend tự dùng mô hình tiếng Lào cục bộ khi đã cài. Trên máy khác, mở Terminal trong `services\ai-pipeline-service` và chạy:

```powershell
..\..\.venv\Scripts\python.exe -m pip install -r requirements-lao.txt
..\..\.venv\Scripts\python.exe setup_lao_voice.py
```

Sau đó khởi động lại backend. Mô hình nằm tại `.models/mms-tts-lao` của service, không đưa vào Git. Chỉ lần cài cần tải mô hình; bước đọc dự phòng không gửi văn bản ra ngoài. Có thể đặt `LAO_TTS_MODEL_DIR` nếu muốn lưu mô hình ở đường dẫn khác. Nhánh dự phòng này là tùy chọn, không bắt buộc cho các ngôn ngữ khác hoặc các kiểm thử CI.

Mô hình dự phòng là [Meta MMS-TTS Lao](https://huggingface.co/facebook/mms-tts-lao), do Meta AI phát triển, giấy phép **CC-BY-NC-4.0**; phần mô hình này dành cho mục đích phi thương mại của đồ án. Các dịch vụ trực tuyến vẫn được thử trước, và backend lưu giọng thực tế cùng thời lượng MP3 để phát lại từ cache.

### Bước 1: Khởi động Backend (FastAPI - Port 8000)
* Nhấp đúp chuột vào file: [`start_backend.bat`](start_backend.bat)
* Chờ terminal hiển thị: `INFO: Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)`

### Bước 2: Khởi động Frontend (React Vite - Port 5173)
* Nhấp đúp chuột vào file: [`start_frontend.bat`](start_frontend.bat)
* Chờ terminal hiển thị: `Local: http://localhost:5173/`

---

## CI/CD trên GitHub Actions

Workflow hiện tại build hai ứng dụng có mã chạy thực tế: `ai-pipeline-service` và `frontend`. Các thư mục dịch vụ khung chưa có Dockerfile không được đưa vào danh sách build.

Khi push lên `main`, CD chạy kiểm thử, build thử container và kiểm tra HTTP trước khi đẩy hai image lên GHCR. Tag `sha-<40 ký tự commit>` được dùng thống nhất khi build, deploy và rollback. CI sẽ thất bại nếu test lỗi, không che lỗi bằng thông báo bỏ qua.

Nếu chỉ chạy trên máy cá nhân, không cần VPS hoặc SSH secrets. Bước deploy VPS mặc định được bỏ qua; build và publish image vẫn chạy. Để dùng bản sửa trên GitHub, cần commit và push các thay đổi của dự án lên `main`. Chạy lại workflow của commit cũ vẫn sử dụng cấu hình cũ.

### Lỗi GHCR `permission_denied: write_package`

Run CD của commit `33b0f54` build thành công nhưng không có quyền push hai package `museum-ai` và `museum-frontend`. Workflow đã khai báo `packages: write`; quyền này không tự cấp quyền ghi lên package có sẵn chưa cho repository truy cập.

CI, CD và Compose production hiện dùng tên riêng `ae86-museum-ai` và `ae86-museum-frontend` để tránh đụng hai package cũ. Khi publish package mới bằng `GITHUB_TOKEN`, GitHub tự liên kết package với repository chạy workflow. Metadata của image vẫn được truyền qua `docker/metadata-action` để gắn nguồn repository.

Nếu package tên mới đã tồn tại và vẫn báo cùng lỗi: mở package đó trong GitHub → **Package settings → Manage Actions access → Add repository**, chọn `ae86` và cấp quyền **Write**, rồi chạy lại CD của commit mới. Không cần xóa package hoặc tạo personal access token. Chính sách tài khoản/tổ chức cũng phải cho phép tạo và ghi package.

Tham khảo: [quyền GITHUB_TOKEN và liên kết container package](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry#pushing-container-images).

Để bật deploy VPS:

1. VPS Linux cần Docker Engine, Docker Compose hỗ trợ `up --wait`, và tài khoản SSH có quyền chạy Docker.
2. Tạo thư mục triển khai, sao chép `.env.production.example` thành `.env.production` trong thư mục đó, đặt `ADMIN_PASSWORD`, `MSSQL_SA_PASSWORD` và `WEB_PORT` theo máy chủ. SQL Server Express và âm thanh được lưu trong các Docker volumes riêng. Máy chủ/container cần đủ tài nguyên để chạy SQL Server.
3. Trong GitHub **Settings → Secrets and variables → Actions**, thêm secrets `SERVER_HOST`, `SERVER_USER`, `SERVER_DEPLOY_PATH`, `SERVER_SSH_KEY`, `SERVER_KNOWN_HOSTS`. Đường dẫn triển khai phải tuyệt đối, không có dấu cách; host dùng tên miền hoặc IPv4 và SSH cổng 22. `SERVER_KNOWN_HOSTS` chứa dòng host key đã xác minh của VPS.
4. Thêm repository variable `DEPLOY_ENABLED` bằng `true`. Nếu dùng environment `production`, bảo đảm quy tắc environment cho phép nhánh `main` triển khai.
5. Địa chỉ mặc định sau deploy là `http://<SERVER_HOST>:8080`. Workflow dùng riêng `docker-compose.prod.yml`; `docker-compose.yml` vẫn dành cho các dịch vụ hạ tầng phát triển.

Lần deploy thành công được ghi trong `.deployed-image-tag` trên VPS. Nếu một lần cập nhật sau đó không qua health check, script thử khôi phục đúng tag của lần thành công trước. Lỗi build hoặc pull image không kích hoạt rollback. Lần deploy đầu tiên chưa có phiên bản trước để khôi phục.

## 🛡️ 2. TRANG QUẢN TRỊ ADMIN (ADMIN CMS DASHBOARD)

Truy cập đường dẫn: **`http://localhost:5173/admin`** (hoặc bấm nút **Quản trị (Admin)** trên thanh menu).

Trang Quản trị cung cấp 2 tính năng trọng tâm:

### 📊 Tính năng 1: Thống Kê Số Người Đang Truy Cập Thời Gian Thực (UC5, FR-21, FR-22)
* 🟢 **Đang Truy Cập (Online Now):** Đếm chính xác số lượng du khách (CCU) đang mở ứng dụng trên điện thoại trong thời gian thực (tự động cập nhật mỗi 3 giây).
* 🎧 **Đang Nghe Thuyết Minh:** Số du khách đang bấm nút Play nghe giọng đọc AI.
* 📱 **Phân loại Thiết bị:** Tỷ lệ du khách dùng Mobile (điện thoại) so với Desktop (máy tính).
* 🌐 **Phân Bố Ngôn Ngữ:** Biểu đồ tỷ lệ du khách đang nghe tiếng gì (Anh, Pháp, Nhật, Hàn, Trung, Việt...).
* 👥 **Danh Sách Phiên Đang Kết Nối (Active Sessions):** Hiển thị chi tiết từng du khách đang xem hiện vật nào, nghe ngôn ngữ gì, dùng máy gì.
* 📜 **Nhật Ký Truy Cập Trực Tiếp (Live Activity Stream):** Theo dõi tức thì từng hành động của du khách khi quét mã QR vào bảo tàng.

### ➕ Tính năng 2: Thêm Hiện Vật Mới & Tự Động Sinh Mã QR (UC3, FR-02, FR-04)
1. Điền thông tin hiện vật: Mã hiện vật (`code`), Tên tiếng Việt, Tên tiếng Anh, Khu vực trưng bày, Thời kỳ lịch sử, Ảnh đại diện và Bài thuyết minh tiếng Việt chuẩn.
2. Bấm nút **"Lưu Hiện Vật & Kích Hoạt Mã QR"**:
   - Hệ thống lưu vào cơ sở dữ liệu.
   - **Tự động sinh ngay mã QR độ nét cao**.
   - Cung cấp nút **Tải ảnh mã QR PNG**, **Sao chép liên kết**, hoặc **Mở nghe thử trực tiếp**.

---

## 📱 3. CÁCH KIỂM THỬ NHIỀU ĐIỆN THOẠI CÙNG LÚC (KHÔNG CHUNG MẠNG 4G/5G)

Hệ thống cho phép **5, 10 hay hàng chục du khách dùng điện thoại 4G/5G hoặc mạng khác nhau** cùng quét mã QR và nghe thuyết minh cùng lúc.

### Bước 1: Mở đường link công khai ra Internet (Cloudflare Tunnel)
* Nhấp đúp vào file: [`start_public_tunnel.bat`](file:///d:/VS%20Code/war-remnants-voice/start_public_tunnel.bat)
* Terminal sẽ tạo ra một đường link HTTPS miễn phí, ví dụ:
  ```text
  https://spin-jewel-garden-adding.trycloudflare.com
  ```

### Bước 2: Hiển thị Biển Mã QR Hiện Vật trên máy tính
1. Mở trình duyệt máy tính vào: `http://localhost:5173/qr-stands`
2. Bấm nút **"🔗 Dán Link Cloudflare Tunnel (Cho điện thoại 4G/5G)"** và dán đường link `https://xxx.trycloudflare.com` vừa tạo.
3. Bấm **Áp dụng** $\rightarrow$ Toàn bộ mã QR của các hiện vật sẽ **tự động cập nhật ngay lập tức** theo link này!

### Bước 3: Lấy điện thoại quét mã QR trên màn hình máy tính
1. Cầm điện thoại (dùng 4G, 5G hoặc WiFi bất kỳ).
2. Mở ứng dụng **Camera chụp ảnh** hoặc **Zalo**.
3. Hướng camera vào mã QR của hiện vật trên màn hình máy tính.
4. Bấm vào liên kết xuất hiện trên màn hình điện thoại:
   - ✅ Điện thoại mở thẳng trang thuyết minh của hiện vật đó (thời gian nạp $\le 1.5$s).
   - ✅ Nhấn nút **"▶ Chạm để bắt đầu nghe thuyết minh"** để nghe âm thanh truyền cảm.
   - ✅ **Phụ đề tự động cuộn chữ và phát sáng theo từng câu đang đọc** (FR-16).
   - ✅ **Trên màn hình Admin (`/admin`), bạn sẽ thấy ngay số lượng "Người Đang Truy Cập (Online Now)" nhảy số lập tức!**

---

## 🗄️ 4. CƠ SỞ DỮ LIỆU SQL SERVER THEO SƠ ĐỒ WAR

Hệ thống có 8 bảng nghiệp vụ theo sơ đồ trong phần III của tài liệu WAR. Tên cột vật lý bám theo sơ đồ; API hiện tại giữ tên trường tương thích qua SQLAlchemy synonyms.

1. **`exhibit`** (Exhibit Core Service): Quản lý thông tin định danh hiện vật (`id`, `code`, `title`, `title_en`, `room_id`, `zone`, `latitude`, `longitude`, `radius`, `thumbnail_url`, `content_version`, `is_published`, `is_active`).
2. **`content_source`** (Nội dung nguồn tiếng Việt): Lưu trữ văn bản gốc chuẩn xác do bảo tàng phê duyệt (`original_text`, `original_audio_url`, `content_version`).
3. **`localization`** (Localization Service): Bản dịch và phụ đề đa ngôn ngữ (`exhibit_id`, `language_code`, `translated_title`, `translated_text`, `timestamps_json`, `is_reviewed`).
4. **`audio_media`**: Metadata âm thanh theo sơ đồ (`localization_id`, `file_path`, `duration`, `file_size`, `format`, `voice_model`, `content_version`); giữ thêm `storage_path`, `bitrate_kbps`, `status` để phục vụ streaming và cache hiện tại.
5. **`tour_route`**: Lộ trình chuyên đề (`name`, `description`, `estimated_duration`, `exhibits_order`, `is_active`, `created_at`).
6. **`glossary`** (Từ điển chuẩn hóa thuật ngữ lịch sử - quân sự): Chuẩn hóa các thuật ngữ nhạy cảm và địa danh lịch sử (`term_vi`, `term_en`, `context_note`, `is_restricted`).
7. **`listening_metric`**: Thống kê ẩn danh (`id` dạng UUID, `exhibit_code`, `language_code`, `listened_duration`, `trigger_type`, `listened_at`); giữ `exhibit_id` như tham chiếu logic.
8. **`supported_language`**: Danh mục 16 ngôn ngữ (`code`, `name_vi`, `native_name`, `flag_icon`, `voice_code`, `is_default`, `is_active`, `sort_order`).

### Kiểu dữ liệu và ràng buộc SQL Server

Khóa định danh dùng `UNIQUEIDENTIFIER`, văn bản đa ngôn ngữ dùng `NVARCHAR`/`NVARCHAR(MAX)`, cờ dùng `BIT`, thời gian dùng `DATETIME2`. JSON được lưu trong `NVARCHAR(MAX)` kèm kiểm tra `ISJSON`. Bản dịch có ràng buộc duy nhất `(exhibit_id, language_code, content_version)` để ngăn trùng phiên bản/ngôn ngữ.

Các quan hệ vật lý theo sơ đồ gồm `content_source → exhibit`, `localization → supported_language`, `audio_media → localization`. `localization.exhibit_id` và các tham chiếu thống kê giữ dạng logic theo chú thích liên dịch vụ của tài liệu. Sửa nội dung tạo phiên bản mới và giữ bản nguồn cũ; xóa nghiệp vụ dùng `is_active = false`.

SQL Server được dùng cho cả máy cá nhân và Docker. Các script PostgreSQL/SQLite trước đây được lưu tại `database/legacy/` để tham khảo, không tham gia chạy ứng dụng. SQLite in-memory chỉ xuất hiện trong kiểm thử đơn vị cô lập (`APP_ENV=test`), không phải database chạy dự án.

---

*Hệ thống được phát triển bởi Nhóm 3 — Đồ án môn học Công Nghệ Phần Mềm (WarRemnantsVoice MVP v1.0)*
