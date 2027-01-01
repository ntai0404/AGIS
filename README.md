# AGIS · Multi-project Engineering Workspace

AGIS dùng chung quy trình Engineering cho nhiều codebase. Mỗi sản phẩm có lịch sử Git, remote, dữ liệu cục bộ và vòng đời phát hành riêng.

```text
AGIS/
├── AGENTS.md
├── README.md
├── .gitignore
├── .gitattributes
├── engineering/
│   ├── pstack/
│   ├── adapters/
│   └── custom/
├── management/
│   ├── <project>/SPEC.md
│   └── CURRENT.md           # Con trỏ phiên local, được tạo khi cần
└── projects/
    └── .gitkeep
```

`AGENTS.md` là điểm vào cho agent. `engineering/pstack/` chứa bản upstream của Lauren Tan. `engineering/custom/` chứa công cụ onboarding và test hồi quy. Adapter dành cho khác biệt giữa các runtime. Custom dành cho thực hành Engineering của AGIS đã chứng minh được giá trị qua công việc thực tế.

## Làm việc với sản phẩm

Dùng workspace đang vận hành làm nguồn sao chép khi tiếp nhận. Đích là thư mục vật lý `projects/<tên>/` chứa toàn bộ Git, source, cấu hình, dữ liệu bị ignore và tài sản agent. Kiểm khả năng chạy trực tiếp từ bản AGIS. Workspace nguồn và runtime hiện có có thể tiếp tục hoạt động.

Sau khi clone, `projects/` chỉ có `.gitkeep`. Để setup hoặc sync, người dùng gửi **đường dẫn thư mục** hoặc **link repo Git**. Nếu yêu cầu chưa có nguồn, hỏi nguồn cần dùng trước khi tìm hoặc tạo workspace.

- **Đường dẫn thư mục:** dùng đúng thư mục được chỉ định làm nguồn, kể cả thư mục dữ liệu chưa dùng Git.
- **Link repo:** kiểm tra bản vật lý dưới `projects/` trước, sau đó kiểm các checkout local liên quan. So danh tính repo với các remote đã cấu hình, kể cả remote khác `origin`. Tên thư mục và độ mới của HEAD chỉ là dấu hiệu tìm kiếm. Nếu bản trong AGIS khớp repo và đã được dùng, tiếp tục từ bản đó. Nếu chỉ có workspace đang vận hành bên ngoài, dùng nó làm nguồn sao chép. Nếu chưa tìm được checkout tương ứng, chạy `git clone -- "<URL-repo>" "<thư-mục-mới-ngoài-AGIS>"` vào vị trí còn trống. Nếu nhiều checkout cùng remote và chưa rõ bản vận hành, hỏi người dùng chọn đường dẫn.
- **Có cả link repo và thư mục local:** đối chiếu danh tính Git của thư mục với link được cung cấp. Khi khớp, lấy local làm nguồn cho tài sản và trạng thái đang dùng. Dùng remote làm mốc đối chiếu revision. Nếu danh tính chưa khớp hoặc thư mục chưa có Git, xác nhận quan hệ giữa hai nguồn trước khi ghép chúng.

Chọn lệnh từ gốc AGIS theo việc cần làm.

| Việc cần làm | Lệnh |
| --- | --- |
| Tiếp nhận lần đầu hoặc thay junction cũ trỏ đúng nguồn | `python engineering/custom/check_onboarding.py --copy <project> "<workspace-nguồn>"` |
| Xác minh lại bản sao đã tiếp nhận | `python engineering/custom/check_onboarding.py <project>` |
| Đối chiếu trước khi sync lại | `python engineering/custom/check_onboarding.py <project> "<workspace-nguồn>"` |

Công cụ lập baseline trong bộ nhớ gồm đường dẫn và hash, kể cả `.git`, file ẩn, dữ liệu và file ignored. Nó chỉ đưa bản sao đã khớp vào vị trí đích. Nếu nguồn thay đổi trong lúc sao chép, lần sao chép đó chưa đủ điều kiện tiếp nhận. Thử lại khi dữ liệu ổn định hoặc lấy snapshot nhất quán bằng cơ chế native của nguồn.

Khi hai bên phân kỳ, giữ cả hai bản. Đối chiếu HEAD, staged/unstaged diff, file untracked, dữ liệu ignored và tài sản nghiệp vụ để xác định bên nào giữ từng thay đổi. Khi được giao hợp nhất, bảo toàn cả các phiên bản xung đột và kiểm lại dữ liệu đã tích lũy bằng cơ chế native phù hợp. Báo riêng kết quả chọn nguồn, toàn vẹn bản sao và trạng thái phụ thuộc runtime đã kiểm.

Đối chiếu cấu hình runtime, liên kết lồng, credential store và đường dẫn MCP/CLI dành cho bản AGIS. Liên kết lồng hoặc kho Git mượn dữ liệu từ nơi khác cần xử lý trước khi tiếp nhận. Khi tài liệu lịch sử dẫn về đường dẫn cũ, đối chiếu file tương ứng trong bản mới. Với credential bên ngoài project hoặc gắn với tài khoản, trình duyệt hay hệ điều hành, ghi rõ phụ thuộc và phần đã xác minh. Chỉ file quản lý AGIS được đưa lên Git mẹ.

Bắt đầu bằng hành vi cần kiểm chứng và lệnh đo hoặc test của sản phẩm. Chọn quy trình pstack khi tác vụ cần đến nó. Khi một lỗi tái diễn, đưa phép kiểm vào codebase sở hữu lỗi. Chỉ đưa thực hành lên AGIS khi nhiều project có cùng nhu cầu.

## Workflow onboarding và check-in

Nếu có baseline tại `projects/.baselines/<project>/` hoặc `projects/.baselines/pre-live-workspaces/<project>/`, công cụ onboarding đối chiếu từng bản với workspace vận hành. Với vault SQLite, transcript và sổ quyết định, kiểm tra cả các bản ghi đã tích lũy. Khi được yêu cầu hợp nhất, giữ bản xung đột trong `.local/onboarding-history/<sha256>/` tại workspace vận hành và kiểm tra Git ignore trước khi lưu. Đọc lại dữ liệu đã khôi phục bằng công cụ native của project.

AGIS sở hữu các tài sản phát sinh khi onboarding, check-in, khảo sát và mô tả project. Cả hai workflow đọc bằng chứng tại workspace sản phẩm đã chọn. Đặc tả và các tài liệu quản lý cần lưu nằm trong `management/<project>/` của AGIS. Tạo thư mục khi có tài sản đầu tiên. Báo cáo trả trong chat, chỉ lưu thành file khi người dùng yêu cầu. Tham chiếu source, test và revision từ tài liệu quản lý; giữ credential, tin nhắn, vault và dữ liệu thô tại workspace vận hành.

**Khi onboarding hoặc đối chiếu nguồn**, xác định Git root, remote đã che credential, branch và HEAD của checkout Git. Chạy `git status --short --untracked-files=all`, `git diff --stat` và `git diff --cached --stat`. Với mọi thư mục, kiểm tra context, cấu hình và dữ liệu nghiệp vụ tại chỗ theo phạm vi yêu cầu.

Nếu workspace đang dùng trên thiết bị khác bản clone, mặc định lấy **workspace trên thiết bị** làm nguồn cho onboarding, chạy thử và lập SPEC. Quy tắc áp dụng cả với file chưa commit, file chỉ có local và trường hợp remote có commit mới hơn. Bản clone và `projects/.baselines/` dùng để đối chiếu. Trong chat, ghi workspace đã chọn, revision và phần khác biệt ảnh hưởng đến kết luận. Nếu nhiều bản local khác nhau và chưa xác định được bản vận hành, trình bày các ứng viên trước thao tác ghi. Việc hợp nhất code, đồng bộ dữ liệu, thay cấu hình, commit hoặc push cần yêu cầu riêng.

Với yêu cầu nghiệp vụ tại project đã tiếp nhận, vào thẳng workspace sản phẩm theo [điểm vào AGIS](AGENTS.md#yêu-cầu-nghiệp-vụ-đã-rõ). Project quy định tài sản cần đọc và công cụ cần gọi cho từng yêu cầu.

### Social Integration

Khi tiếp nhận hệ thống tích hợp, áp dụng [skill đặc tả](engineering/custom/project-spec/SKILL.md) cho các chức năng và luồng nghiệp vụ của workspace đó.

Đọc hướng dẫn và playbook check-in nếu có trong workspace người dùng đã chọn. Dùng công cụ native của nguồn đó. Khi trả kết quả, nêu khoảng thời gian, múi giờ, phạm vi dữ liệu đọc được và thời điểm đồng bộ hoặc tạo snapshot.

### Software Project

1. Tại workspace đã chọn, đọc manifest, entry point, đường đi của một yêu cầu, lớp lưu trữ/tích hợp và test. Đối chiếu chức năng công bố với route hoặc lệnh thực, ghi điều kiện cấu hình.
2. Khi check-in commit, xác định base và head. Với một commit thường dùng `git diff --name-status HEAD^ HEAD` rồi `git diff HEAD^ HEAD -- <path>`. Với merge ghi rõ parent đem so, với commit đầu dùng `git show --root`. Báo riêng thay đổi staged, unstaged và untracked. Theo [blast-radius](engineering/pstack/skills/blast-radius/SKILL.md), tìm caller hoặc hợp đồng bị ảnh hưởng rồi chạy phép thử quan sát được hành vi ấy.
3. Dùng [skill đặc tả](engineering/custom/project-spec/SKILL.md) và [mẫu SPEC](engineering/custom/project-spec/SPEC.template.md) để lập `management/<project>/SPEC.md`. Khi check-in commit, đối chiếu diff với ID chức năng, cập nhật mục bị ảnh hưởng và kiểm lại bằng chứng. Trả kết quả check-in trong chat.

## Phiên bản pstack

- Nguồn chính thức: [cursor/plugins, thư mục pstack](https://github.com/cursor/plugins/tree/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack).
- Nhánh nguồn `main`, commit `cdc384e8db8b16cd19717e2d12ed5597c10eaeeb`.
- Git tree của `pstack/` là `defc4895e1ba72b7192d051a9560ee9d0c6ad363`. Manifest khai báo phiên bản `0.15.51`. Giấy phép nằm trong [LICENSE](engineering/pstack/LICENSE).

Khi đồng bộ, lấy commit mới của `main` từ repo nguồn và thay toàn bộ `engineering/pstack/` bằng subtree `<commit>:pstack`, giữ nguyên byte và mode Git. Cập nhật commit, tree và phiên bản ở trên. Từ repo nguồn, dùng `git rev-parse <commit>:pstack` để lấy tree chuẩn. Sau khi stage trong AGIS, chạy `git write-tree --prefix=engineering/pstack/` và đối chiếu hai SHA. Chúng phải trùng nhau. Dùng `git diff -- engineering/pstack/` để kiểm tra thay đổi chưa stage.

## Phạm vi Git của AGIS

**AGIS chia sẻ quy trình, skill, mẫu và công cụ kiểm tra SPEC. Mỗi người giữ dữ liệu và đặc tả của mình trên máy.** Khi tiếp nhận project, agent vẫn đọc source, lập `management/<project>/SPEC.md` theo [quy trình onboarding](#workflow-onboarding-và-check-in) và kiểm tra cấu trúc. Khi check-in commit, agent cập nhật các mục bị ảnh hưởng. Lệnh `check_onboarding.py --copy` chỉ phụ trách sao chép và kiểm tra workspace.

- Git của AGIS bỏ qua `management/` (gồm SPEC, báo cáo và `CURRENT.md`) và các workspace trong `projects/`. Chỉ `projects/.gitkeep` rỗng được phép vào index trong hai thư mục này. Mỗi repo sản phẩm vẫn có lịch sử và remote riêng.
- Sau khi clone, bật kiểm tra trước commit bằng `git config --local core.hooksPath .githooks`. Nếu đã có hook riêng, gọi `python -B engineering/custom/check_git_boundary.py` trong hook đó. Hook và CI kiểm tra toàn bộ index theo `.gitignore` đã stage, kể cả file được thêm bằng `git add -f`. Phép kiểm này chạy offline.
- Mỗi ngoại lệ trong `.gitignore` phải bắt đầu bằng `!/` và có tên đầu tiên cố định. Giữ dữ liệu riêng ngoài tài liệu dùng chung và dữ liệu mẫu trong test.

### Sao chép tài liệu sang repo khác

Chỉ thiết lập đích khi người dùng yêu cầu sao chép một tài liệu Markdown sang repo sản phẩm hoặc repo của nhóm bên ngoài AGIS. Chạy từ thư mục gốc AGIS.

```text
python -B engineering/custom/check_git_boundary.py --bind <project> <source-remote> --to <source|đường-dẫn-checkout-ngoài>
python -B engineering/custom/check_git_boundary.py --prepare <project>
```

- `--to source` chọn repo sản phẩm và remote nguồn. Có thể chỉ định đường dẫn đến một checkout khác và dùng `--target-remote <tên>` để chọn remote. Công cụ đối chiếu URL fetch và push của đích với các remote AGIS và từ chối đích trùng.
- Mặc định tài liệu là `SPEC.md`. Dùng `--asset <tên-file.md>` cho tài liệu khác và `--source <đường-dẫn>` khi nguồn nằm ngoài AGIS. Lệnh `--bind` lưu lựa chọn trong `.git/config` trên máy. Lệnh `--prepare` kiểm lại repo, nhánh, quyền truy cập và xung đột trước khi sao chép. Cả hai lệnh đều không tự commit hay push.
- Công cụ xác minh repo private bằng `gh` (GitHub.com), `glab` (GitLab.com) hoặc `BITBUCKET_ACCESS_TOKEN` (Bitbucket.org). Đích public ngoài AGIS cần thêm `--public` khi thiết lập.

### Giữ SPEC khi cập nhật từ bản AGIS cũ

`git rm --cached` giữ file trên máy thực hiện lệnh. Trên máy khác, `git pull` có thể xóa bản SPEC từng được Git theo dõi. Việc ngừng theo dõi vẫn giữ các phiên bản đã commit trong lịch sử Git.

**Trước khi pull** trên máy có SPEC cũ, chạy PowerShell từ gốc AGIS để sao lưu ra thư mục riêng trong hồ sơ người dùng. Kiểm tra bản sao tại đường dẫn được in ra trước khi cập nhật.

```powershell
$backup = Join-Path $HOME ("AGIS-management-" + [guid]::NewGuid().ToString("N"))
Copy-Item -LiteralPath .\management -Destination $backup -Recurse -Force -ErrorAction Stop
$backup
```

**Sau khi pull**, ưu tiên lấy file bị thiếu từ bản sao lưu để giữ cả thay đổi chưa commit. Nếu không có bản sao, thay `sample` bằng tên project bên dưới. Lệnh tìm commit đã gỡ file, lấy lại bản ở commit cha và chỉ ghi vào thư mục làm việc. Cách này giữ mã hóa tiếng Việt trên PowerShell 5.1 ngay cả khi pull nhiều commit.

```powershell
$spec = 'management/sample/SPEC.md'
if (-not (Test-Path -LiteralPath $spec)) {
    git check-ignore -q -- $spec
    if ($LASTEXITCODE -ne 0) { throw "Git chưa bỏ qua $spec" }
    $removed = git log -1 --format=%H --diff-filter=D -- $spec
    if ($LASTEXITCODE -ne 0 -or -not $removed) { throw "Không tìm thấy lần gỡ $spec trong lịch sử local" }
    git restore --source="$($removed)^" --worktree -- $spec
    if ($LASTEXITCODE -ne 0) { throw "Không thể khôi phục $spec" }
}
python -B engineering/custom/project-spec/check_spec_structure.py $spec
```
