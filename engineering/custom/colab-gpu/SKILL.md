---
name: colab-gpu
description: Vận hành GPU/CPU từ xa trên Google Colab qua `google-colab-cli` (v0.8.1+), hỗ trợ chạy song song và xoay nhiều tài khoản Colab Free (Acc 1 `oauth2`, Acc 2..N `adc` cô lập bằng `CLOUDSDK_CONFIG` + `--config`), kỷ luật dọn session và xử lý lỗi lock sandbox Windows.
---

# Colab GPU Operator

Dùng skill này khi cần chạy tác vụ Python/ML trên Google Colab (`CPU` hoặc `1× Tesla T4 15 GB` VRAM trên tài khoản Free) qua `google-colab-cli` (`uv tool install google-colab-cli`, Python 3.12+), đặc biệt khi cần chạy song song hoặc xoay vòng nhiều tài khoản mà không phải đăng xuất.

## 1. Cấu hình & Xoay nhiều tài khoản song song

Mọi cờ toàn cục (`--auth`, `--config`) **phải đặt trước subcommand** (`colab [GLOBAL OPTIONS] <subcommand> ...`).

| Tài khoản | Cơ chế Auth | Cách gọi trong PowerShell |
| --- | --- | --- |
| **Acc 1** (mặc định) | `oauth2` (keyring cục bộ) | `colab <cmd> ...` |
| **Acc 2** (song song) | `adc` + state tách biệt | `$env:CLOUDSDK_CONFIG = "$env:USERPROFILE\.config\gcloud-acc2"; colab --auth adc --config "$env:USERPROFILE\.config\colab-cli\acc2.json" <cmd> ...` |
| **Acc N** (mở rộng) | `adc` + state tách biệt | `$env:CLOUDSDK_CONFIG = "$env:USERPROFILE\.config\gcloud-accN"; colab --auth adc --config "$env:USERPROFILE\.config\colab-cli\accN.json" <cmd> ...` |

### Thêm tài khoản mới (`Acc N`) một lần duy nhất

```powershell
$acc = "accN"
$env:CLOUDSDK_CONFIG = "$env:USERPROFILE\.config\gcloud-$acc"
gcloud auth application-default login --scopes="openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory"
colab --auth adc --config "$env:USERPROFILE\.config\colab-cli\$acc.json" whoami
```

- Phải giữ đủ **cả 4 scope** (`openid`, `cloud-platform`, `userinfo.email`, `colaboratory`), nếu thiếu backend Colab sẽ trả `401`/`403`.
- Kiểm tra nhanh tài khoản đang hoạt động và phiên đang mở bằng `whoami` và `sessions` (chỉ đọc, không cấp phát VM).
- Không nhầm `colab auth` với đăng nhập CLI: `colab auth` chỉ dùng để bơm credential GCP vào trong VM, không sửa lỗi `401`/`403` của CLI.

## 2. Quy trình vận hành & Kỷ luật GPU

1. **Ưu tiên kiểm tra trên CPU trước khi thuê GPU:** Mở phiên CPU (`colab ... new -s <name>` không gắn `--gpu`) để kiểm tra phiên bản Python/CUDA, `pip`, `import`, chữ ký hàm và đường dẫn dữ liệu trước khi cấp phát `--gpu T4`.
2. **Luôn đặt tên phiên (`-s <name>`):** Không bỏ trống `-s` để tránh tên ngẫu nhiên khó theo dõi khi chạy song song nhiều tài khoản.
3. **Chỉ định đúng loại GPU cho tài khoản Free (`--gpu T4`):** Giá trị `--gpu` không hợp lệ sẽ tự fallback sang `A100` và gây lỗi `400` trên tài khoản Free.
4. **Thư mục làm việc chuẩn trên VM là `/content`:**
   - Tạo phiên GPU: `colab ... new -s <name> --gpu T4`
   - Tải dữ liệu lên: `colab ... upload <local_path> /content/<remote_path>`
   - Chạy script Python cục bộ trên kernel từ xa: `colab ... exec -s <name> -f <script.py>` (kernel giữ nguyên trạng thái biến/import giữa các lần `exec`).
   - Tải kết quả về máy: `colab ... download /content/<remote_path> <local_path>`
   - Job chạy một lần tự dọn VM (không cần tải file riêng sau khi kết thúc): `colab ... run --gpu T4 -s <name> <script.py> [args...]`
5. **Cấm gọi lệnh yêu cầu TTY từ agent:** Không chạy `colab repl`, `colab ssh` (thiếu `-- <cmd>`), `colab auth` hoặc `colab drivemount` trực tiếp từ agent vì sẽ treo hoặc tạo VM tính phí ngoài ý muốn.
6. **Luôn tắt VM ngay khi xong hoặc gặp lỗi:**
   - Tắt đúng phiên: `colab ... stop -s <name>` (hoặc `colab ... stop --all` cho tài khoản đó).
   - Xác minh không còn phiên treo: `colab ... sessions`.
   - Khi cần lưu lại bằng chứng/log: `colab ... log -s <name> -o summary.ipynb` (hoặc `.md` / `.txt`).

### Mẫu PowerShell đầy đủ cho một lượt chạy (ví dụ Acc 2)

```powershell
$env:CLOUDSDK_CONFIG = "$env:USERPROFILE\.config\gcloud-acc2"
$cfg = "$env:USERPROFILE\.config\colab-cli\acc2.json"
$s = "job-t4"

try {
  colab --auth adc --config $cfg new -s $s --gpu T4
  if ($LASTEXITCODE -ne 0) { throw "Provision failed" }

  colab --auth adc --config $cfg upload .\inputs.zip /content/inputs.zip
  colab --auth adc --config $cfg exec -s $s -f .\worker.py
  if ($LASTEXITCODE -ne 0) { throw "Worker failed" }

  colab --auth adc --config $cfg download /content/outputs.zip .\outputs.zip
} finally {
  colab --auth adc --config $cfg stop -s $s
  colab --auth adc --config $cfg sessions
}
```

## 3. Lỗi thường gặp & An toàn biên

- **Lỗi `PermissionError: [WinError 5] Access is denied` tại `...\.config\colab-cli\settings.json.lock`:** Ở `google-colab-cli v0.8.1`, mọi lệnh đều gọi `auto_update.run_background_check()` và khóa file `settings.json.lock` trong `$env:USERPROFILE\.config\colab-cli\`. Nếu môi trường thực thi nằm trong sandbox chặn quyền ghi thư mục cấu hình người dùng, chạy lệnh `colab` **ngoài sandbox** (host shell có quyền hợp lệ) hoặc nhờ người dùng chạy trực tiếp; không tìm cách lách biên sandbox.
- **Mất phiên (`404`/`401` khi `exec`):** Backend đã thu hồi VM; chạy `colab ... sessions` để dọn state cục bộ rồi tạo lại phiên mới bằng `new`. Nếu kernel bị treo nhưng VM còn sống, dùng `colab ... restart-kernel -s <name>`.
- **An toàn credential & Git:** Tuyệt đối không đưa thư mục `.config\gcloud-acc*`, file `acc*.json`, token OAuth hay email tài khoản vào repo Git hay tài liệu công khai.
