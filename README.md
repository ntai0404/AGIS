# AGIS

AGIS là workspace tổng, vận hành theo vai trò Chief of Staff. Các thành phần nằm trực tiếp ở gốc AGIS, không có thư mục bao ngoài `chief-of-staff`.

Workspace điều phối cho Codex, dựng theo blueprint cộng đồng gồm `prompt.md`, `skills/`, `rules/`, `bots/`. Người dùng đã chấp nhận blueprint này dựa trên hệ thống Lauren Tan giới thiệu. Đây không phải repository hay prompt chính thức của Lauren.

Tầng tổng tiếp nhận yêu cầu, lập brief, theo dõi việc mở và đánh giá bằng chứng. Danh mục bot hiện rỗng. Chưa có dịch vụ nền, lịch chạy, connector hoặc bot chuyên trách được tích hợp.

## Bắt đầu

Mở chính thư mục `AGIS` làm workspace trong Codex. Tạo phiên mới để nạp [AGENTS.md](AGENTS.md), rồi gửi yêu cầu bình thường. Trong terminal, từ thư mục này:

```powershell
codex -C .
```

Máy kiểm thử có CLI toàn cục `0.134.0`, bị model mặc định từ chối vì quá cũ. Bản đã chạy thành công là `0.172.0`. Nếu gặp cùng lỗi, dùng bản cố định trong cache tạm mà không thay CLI toàn cục:

```powershell
$cosNpmCache = Join-Path $env:TEMP 'chief-of-staff-npm-cache'
npx --yes --cache $cosNpmCache --package @openai/codex@0.172.0 codex -C .
```

Lệnh cần Node.js, npm và phiên Codex đã xác thực. Lần đầu có thể tải package. Hướng dẫn giao diện ứng dụng là cách mở workspace; kiểm chứng tự động lần này được thực hiện bằng CLI.

Ví dụ yêu cầu đầu tiên:

```text
Kiểm tra trạng thái workspace, cho biết việc tầng tổng làm được ngay và có bot nào sẵn sàng nhận việc chưa.
```

Cũng có thể gọi `$chief-of-staff` trong Codex khi skill đã xuất hiện. Nếu chưa xuất hiện, mở phiên mới tại đúng thư mục này. Không cần cài skill toàn cục hoặc chỉnh cấu hình cá nhân.

## Tài liệu

- [Kiến trúc và trách nhiệm](docs/architecture.md).
- [Nguồn đã đối chiếu và phần chuyển thể](docs/sources.md).
- [Cách vận hành và tiếp tục qua phiên](docs/operations.md).
- [Kịch bản kiểm chứng](docs/verification.md).
- [Kết quả kiểm chứng thực tế](docs/verification-results.md).

## Kiểm tra cấu trúc

Cần Python 3.9 trở lên, không có thư viện bên ngoài:

```powershell
python scripts/check_workspace.py --empty-roster
```

Lệnh kiểm tra file bắt buộc, liên kết nội bộ, metadata skill và việc chưa tích hợp bot. Nó không chứng minh mô hình thực hiện đúng hoặc kết nối với bot tương lai đã hoạt động. Xem kết quả chạy thật trong tài liệu kiểm chứng.
