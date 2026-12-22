# Guide 0 — Chuẩn bị tài khoản AWS, IAM quyền hẹp, công cụ máy & khoá OpenAI

- **Vị trí trong bộ deploy:** Khâu `01` (bước chuẩn bị trước khi dựng hạ tầng). Guide kế: [`1_tao_nen_tang_va_bi_mat.md`](./1_tao_nen_tang_va_bi_mat.md).
- **Trạng thái kiểm chứng:** các bước kiểm tra công cụ trên máy local đã kiểm chứng cấu hình; các thao tác bấm trên trang AWS Console và OpenAI Platform do chủ dự án trực tiếp thực hiện (nhóm agent không đăng nhập vào tài khoản thật).

---

## 1. Mục tiêu, chi phí & điều kiện vào

### Mục tiêu
Chuẩn bị đủ 4 nền tảng bắt buộc trước khi chạy Terraform:
1. Tài khoản gốc (*Root user*) được bảo vệ bằng **MFA** (*Multi-Factor Authentication* — xác thực 2 lớp).
2. Một người dùng IAM (*Identity and Access Management*) riêng tên **`hue-rag-deploy`** chỉ dùng từ dòng lệnh (CLI) với **2 tờ quyền tách biệt**:
   - Quyền vận hành thường xuyên hẹp [`hue-rag-deploy-policy.json`](../iam/hue-rag-deploy-policy.json) (`HueRagDeployAccess`),
   - Quyền bootstrap IAM dùng tạm lúc tạo/huỷ vai trò EC2 & Scheduler [`hue-rag-bootstrap-policy.json`](../iam/hue-rag-bootstrap-policy.json) (`HueRagBootstrapIAMAccess` — chỉ gắn tạm khi tạo/huỷ tầng `01`, rồi gỡ ra ngay).
3. Đủ 4 công cụ trên máy WSL (`terraform`, `aws`, `docker`, `session-manager-plugin`).
4. Một **khoá OpenAI riêng** trong project `hue-rag-deploy` đã bật **trần chi tiêu cứng (`Enforce a hard limit`)** và **tắt tự nạp tiền (`Use auto-reload`)**.

### Chi phí
- **AWS:** **`$0`** — tạo người dùng IAM, nhóm quyền, chính sách và khoá truy cập không tốn tiền.
- **OpenAI:** tạo project và khoá API miễn phí; chỉ tính tiền theo số lượt hỏi thử sau này (khoảng `$0,0004–$0,002 USD/câu` trên `gpt-6-luna`).

### Điều kiện vào
- Tài khoản AWS mới có sẵn gói **`$100 USD` tín dụng** và **dành riêng cho đồ án `hue_rag`** (không chứa máy chủ hay dữ liệu của dự án khác):
  - **Khuyến nghị giữ `Free plan` (cầu chì không bao giờ trừ thẻ ngân hàng khi hết credit):** dùng dòng máy x86_64 thế hệ mới được AWS mở sẵn trên Free Plan là **`c7i-flex.large` (`4 GiB RAM`)** hoặc **`m7i-flex.large` (`8 GiB RAM`)**; đồng thời có thể làm 5 nhiệm vụ trải nghiệm trên AWS Console để nhận thêm tới **`+100 USD` tín dụng miễn phí**.
  - **Nếu tài khoản đang ở `Paid plan`:** mặc định dùng **`m7i-flex.large` (`8 GiB RAM`, Pha 1)** / **`m7i-flex.xlarge` (`16 GiB RAM`, Pha 2)** (hỗ trợ `AVX-512 VNNI` cho ONNX; vẫn có thể đổi sang `t3a.medium` / `t3a.large` nếu muốn).
  - **Cách kiểm tra trước khi làm (trên AWS Console bằng Root user):** mở **Billing and Cost Management → Credits** để xem số dư `$100` và **ngày hết hạn tín dụng** (đảm bảo phủ qua ngày bảo vệ `09/01/2027`), xem tài khoản đang ở `Free plan` hay `Paid plan`, và vào **EC2 (`ap-southeast-1` — Singapore) → Limits / Service Quotas** xác nhận hạn mức *Running On-Demand Standard instances* đủ chạy `2–4 vCPU`.
- Tài khoản OpenAI có sẵn số dư trả trước cho `gpt-6-luna`.
- Máy WSL Ubuntu tại `/home/minhhieu/hue_rag`.

---

## 2. Đầu vào cần chép từ bước trước

Đây là guide đầu tiên nên chưa có đầu ra từ bước trước. Bạn cần mở sẵn 2 file chính sách quyền trong repo:

- `deploy/01_nen_tang_va_bi_mat/iam/hue-rag-deploy-policy.json` (**vận hành thường xuyên `HueRagDeployAccess`**)
- `deploy/01_nen_tang_va_bi_mat/iam/hue-rag-bootstrap-policy.json` (**bootstrap IAM ngắn hạn `HueRagBootstrapIAMAccess`**)

Ý nghĩa ranh giới quyền của 2 file (áp dụng trên **tài khoản AWS riêng cho đồ án `hue_rag`**):
- **`HueRagDeployAccess` (gắn thường xuyên):** cấp quyền hẹp cho đúng dự án `hue-rag` tại vùng Singapore `ap-southeast-1` gồm S3 `hue-rag-artifacts-*`, ECR `hue-rag*`, SSM `/hue-rag/*`, `iam:PassRole` **chỉ định danh chính xác** `role/hue-rag-instance-role` (cho `ec2.amazonaws.com`) và `role/hue-rag-scheduler-role` (cho `scheduler.amazonaws.com`), EventBridge Scheduler `hue-rag-*`, SNS `hue-rag-*`, Budgets `hue-rag-*`, quyền `ec2:Describe*`/`ec2:Get*` cùng các action dựng/dừng/gắn thẻ/xoá EC2 & EBS tại `ap-southeast-1` (phạm vi EC2 áp dụng cho tài khoản đồ án riêng này — không dùng chung với tài khoản có hạ tầng sản xuất khác), CloudWatch Logs `/hue-rag/*` (kèm `logs:TestMetricFilter`, `logs:StopQuery`), CloudWatch Alarms/Dashboards `hue-rag-*` (kèm `cloudwatch:GetMetricData`), và quyền đọc kiểm sạch `tag:GetResources`. Chính sách thường xuyên **không** có quyền tạo/sửa/xoá IAM user, role, trust policy hay gọi model AWS.
- **`HueRagBootstrapIAMAccess` (chỉ gắn tạm đúng lúc tạo/phá tầng `01` rồi gỡ ngay):** chỉ chứa quyền tạo/sửa/gắn/xoá đúng `role/hue-rag-instance-role`, `role/hue-rag-scheduler-role` và `instance-profile/hue-rag-instance-profile`. Vì cả hai vai IAM đã được tạo sẵn một lần ở tầng `01`, bạn **chỉ gắn tạm** khi `apply`/`destroy` tầng `01` (bật/tắt lịch `auto_stop_enabled` / `auto_start_enabled` ở tầng `03` không cần gắn lại quyền Root này!), rồi **gỡ ra ngay lập tức** sau khi xong.

---

## 3. Từng lệnh chạy theo thứ tự (kèm giải thích vì sao)

*(Bước 1–4 bấm trên trình duyệt bằng **tài khoản gốc AWS**; từ Bước 5 trở đi gõ trên máy WSL.)*

### Bước 1 — Đăng nhập Root user & kiểm tra MFA
1. Truy cập `https://aws.amazon.com/console/` → chọn **Root user** → đăng nhập bằng email tài khoản AWS mới.
2. Bấm tên tài khoản ở góc phải trên → **Security credentials** → mục **Multi-factor authentication (MFA)**: nếu chưa có thiết bị nào, bấm **Assign MFA device**, quét mã QR bằng ứng dụng Authenticator trên điện thoại (như Google Authenticator / Authy) để hoàn tất.
   - *Vì sao:* tài khoản gốc có toàn quyền trên cả gói `$100` và thẻ thanh toán; bật MFA giúp chặn truy cập trái phép nếu lộ mật khẩu.

### Bước 2 — Tạo 2 chính sách quyền: `HueRagDeployAccess` (thường xuyên) & `HueRagBootstrapIAMAccess` (tạm thời)
1. Trên AWS Console, tìm dịch vụ **IAM** → chọn **Policies** → **Create policy**.
2. Chuyển sang thẻ **JSON**, xoá nội dung mặc định và dán **nguyên văn** toàn bộ nội dung file `deploy/01_nen_tang_va_bi_mat/iam/hue-rag-deploy-policy.json` (từ dấu `{` đầu đến dấu `}` cuối).
3. Bấm **Next** → đặt Policy name: `HueRagDeployAccess`, Description: `Quyen van hanh hue_rag 01-05 (khong tao/sua IAM role)` → **Create policy**.
4. Lặp lại thao tác **Create policy** một lần nữa với file `deploy/01_nen_tang_va_bi_mat/iam/hue-rag-bootstrap-policy.json`, đặt Policy name: `HueRagBootstrapIAMAccess`, Description: `Quyen bootstrap tam cho IAM role hue_rag` → **Create policy**.
   - *Vì sao:* tách riêng quyền dựng/xoá IAM role khỏi khoá CLI dùng hằng ngày theo nguyên tắc *quyền tối thiểu* (*least privilege*) — nếu khoá CLI vô tình bị lộ lúc vận hành, người cầm khoá không thể tạo vai trò mới hay sửa trust policy để leo thang quyền.

### Bước 3 — Tạo nhóm quyền `HueRagDeploy`
1. Trong **IAM** → **User groups** → **Create group**.
2. Đặt tên nhóm: `HueRagDeploy`.
3. Ở mục **Attach permissions policies**, tìm và tick chọn **`HueRagDeployAccess`** (và nếu chuẩn bị chạy ngay Guide 1 liền sau bước này, bạn có thể tick tạm thêm **`HueRagBootstrapIAMAccess`**, nhớ gỡ ngay cuối Guide 1 Bước 4) → **Create group**.
   - *Vì sao:* gắn quyền vào nhóm giúp dễ bật/tắt `HueRagBootstrapIAMAccess` đúng lúc cần mà không chạm tới user hay Access Key.

### Bước 4 — Tạo người dùng IAM `hue-rag-deploy` và Access Key
1. Trong **IAM** → **Users** → **Create user**.
2. Đặt User name: `hue-rag-deploy`. **KHÔNG tick** ô *"Provide user access to the AWS Management Console"* (người dùng này chỉ thao tác bằng dòng lệnh).
3. Bấm **Next** → chọn **Add user to group** → tick **`HueRagDeploy`** → **Next** → **Create user**.
4. Bấm vào tên **`hue-rag-deploy`** vừa tạo → thẻ **Security credentials** → kéo xuống mục **Access keys** → **Create access key** → chọn **Command Line Interface (CLI)** → tick xác nhận → **Create access key**.
5. Màn hình hiện **Access key** và **Secret access key** đúng **1 lần duy nhất**. Giữ nguyên tab trình duyệt đó để copy ở Bước 5 rồi mới đóng. **Tuyệt đối không dán khoá bí mật vào bất kỳ file nào trong thư mục git dự án hay cửa sổ chat.**

### Bước 5 — Lưu khoá vào AWS CLI profile trên máy WSL và đăng xuất Root user
Trên máy WSL, chạy lệnh cấu hình profile riêng:

```bash
aws configure --profile hue-rag-deploy
# AWS Access Key ID:      <dán mã khoá từ Bước 4>
# AWS Secret Access Key:  <dán khoá bí mật từ Bước 4>
# Default region name:    ap-southeast-1
# Default output format:  json
```

Sau khi cấu hình xong, quay lại trình duyệt bấm đóng trang Access key và **đăng xuất khỏi Root user**.
- *Vì sao:* lưu vào profile đặt tên riêng `hue-rag-deploy` trong `~/.aws/` để không ghi đè hồ sơ mặc định (nếu máy bạn từng có hồ sơ khác) và luôn trỏ cố định vùng `ap-southeast-1` (Singapore).

### Bước 6 — Xuất biến môi trường & kiểm tra bộ công cụ trên WSL
Mỗi lần mở cửa sổ terminal mới để deploy, xoá sạch các biến credential cũ (nếu còn từ phiên khác, **chỉ in tên biến — không bao giờ in giá trị bí mật**), đặt 3 biến hồ sơ/vùng và đối chiếu tài khoản kỳ vọng `aws_account_id`:

```bash
unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN
compgen -v AWS_ || true
export AWS_PROFILE=hue-rag-deploy
export AWS_REGION=ap-southeast-1
export AWS_DEFAULT_REGION=ap-southeast-1
aws sts get-caller-identity --query '[Account,Arn]' --output text
```

- *Vì sao:* phải `unset` 3 biến khoá phiên trước để không ghi đè `AWS_PROFILE`; `compgen -v AWS_` chỉ liệt kê tên biến (tránh lộ khoá ra màn hình); đặt đồng thời cả `AWS_REGION` lẫn `AWS_DEFAULT_REGION` cùng `ap-southeast-1` vì Terraform và AWS CLI đọc thứ tự ưu tiên khác nhau; `sts get-caller-identity` xác nhận đúng mã tài khoản `12` chữ số (`aws_account_id`) và đúng người dùng `hue-rag-deploy` trước khi chạm hạ tầng.

Kiểm tra 4 công cụ bắt buộc trên máy WSL (chạy cùng môi trường WSL — không trộn `aws.exe` của Windows với `session-manager-plugin` của WSL):

```bash
uname -m
terraform version
aws --version
docker --version && docker compose version
session-manager-plugin --version
```

Nếu lệnh cuối báo `command not found`, kiểm tra `uname -m` là `x86_64` rồi cài gói chính thức từ AWS cho Ubuntu `x86_64` vào thư mục `/tmp` với tuỳ chọn fail-fast (`curl -fsSL`):

```bash
(
  set -e
  [ "$(uname -m)" = "x86_64" ] || { echo "May khong phai x86_64 — chon dung goi kien truc tuong ung"; exit 1; }
  cd /tmp
  curl -fsSL "https://s3.amazonaws.com/session-manager-downloads/plugin/latest/ubuntu_64bit/session-manager-plugin.deb" -o session-manager-plugin.deb
  sudo dpkg -i session-manager-plugin.deb
  rm -f /tmp/session-manager-plugin.deb
)
session-manager-plugin --version
```

- *Vì sao:* Terraform (>= 1.17) dựng hạ tầng, AWS CLI giao tiếp API AWS, Docker đóng gói ảnh, và `session-manager-plugin` cho phép mở terminal vào máy chủ EC2 qua SSM mà không cần mở cổng SSH `22`.

### Bước 7 — Tạo khoá OpenAI riêng có trần cứng (`Enforce a hard limit`)
Truy cập `https://platform.openai.com` và thực hiện:
1. Góc trái trên (ô chọn project) → **Create project** → đặt tên **`hue-rag-deploy`**.
   - *Vì sao:* tách riêng chi phí và nhật ký sử dụng của bản deploy trên AWS khỏi khoá chạy thử ở local (`.env`).
2. Vào **Project settings** → **Limits** → mục **Spend** → **Edit spend limit**:
   - Nhập mức trần tháng hợp lý (ví dụ `5` hoặc `10` USD — với giá `gpt-6-luna` ~`$0,0004–$0,002 USD/câu`, 500 lượt/ngày chỉ hết dưới `~$1 USD/ngày`).
   - Bật công tắc **"Enforce a hard limit"** → **Save**.
   - *Bài học thực tế:* nếu không bật *Enforce a hard limit*, con số nhập vào chỉ đóng vai trò cảnh báo qua email chứ không chặn cuộc gọi API.
3. Vào **Billing** → kiểm tra số dư trả trước (**Credit balance**) và **TẮT** mục **"Use auto-reload"** (mặc định OpenAI thường bật sẵn khi thiết lập nạp tiền).
   - *Bài học thực tế:* phía OpenAI ghi nhận cả *hard limit* lẫn hết *credit balance* đều **không ngắt tức thời** (có thể lố nhẹ một vài giây/yêu cầu). Do đó bản deploy luôn kết hợp trần lượt theo ngày ngay trong code ứng dụng (`HUE_LUOT_MOI_NGAY=200`, `HUE_LUOT_TONG_MOI_NGAY=1000` — đủ rộng khi phòng bảo vệ dùng chung 1 mạng Wi-Fi trường mà vẫn khoá trần an toàn).
4. Trong project `hue-rag-deploy` → **API keys** → **Create new secret key** → lưu tạm vào trình quản lý mật khẩu cá nhân để dùng ở Guide 1 (nạp vào SSM) và Guide 2 (chạy thử local). **Không dùng lại khoá trong file `.env` local.**

---

## 4. Đầu ra đúng phải thấy

| Mục kiểm tra | Đầu ra mong đợi |
|---|---|
| `aws sts get-caller-identity` | JSON có `"Arn": "arn:aws:iam::<account_id>:user/hue-rag-deploy"` |
| `aws configure get region --profile hue-rag-deploy` | `ap-southeast-1` |
| `terraform version` | `Terraform v1.17.x` (từ `1.17.0` đến `< 2.0.0`) |
| `session-manager-plugin --version` | In ra số phiên bản (ví dụ `1.2.xxx.0`) |
| Trang OpenAI Project `hue-rag-deploy` | Thấy dòng *Monthly spend limit* đã bật *Enforce a hard limit*, *Auto-reload* ở trạng thái tắt |

---

## 5. Lệnh tự kiểm tra PASS / FAIL

Chạy cụm lệnh kiểm tra sau trên máy WSL (đảm bảo đã chạy `export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1 AWS_DEFAULT_REGION=ap-southeast-1`):

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1 AWS_DEFAULT_REGION=ap-southeast-1

# 1. Đúng tài khoản (12 chữ số khớp aws_account_id), đúng người, đúng vùng
aws sts get-caller-identity --query '[Account,Arn]' --output text
aws configure get region

# 2. Kiểm tra quyền bị chặn đúng như thiết kế (PASS khi báo AccessDenied)
aws iam list-users 2>&1 || true

# 3. Kiểm tra được phép đọc EC2 ở vùng Singapore (PASS khi trả về [] hoặc danh sách, không lỗi)
aws ec2 describe-vpcs --region ap-southeast-1 --query 'Vpcs[].VpcId'

# 4. Kiểm tra bị chặn EC2 ở vùng khác ngoài Singapore (PASS khi báo UnauthorizedOperation)
aws ec2 describe-vpcs --region us-east-1 2>&1 || true
```

**Tiêu chí PASS:**
- Lệnh 1 in đúng mã `12` chữ số tài khoản AWS của bạn (`aws_account_id`) kèm `.../user/hue-rag-deploy`, và `aws configure get region` in `ap-southeast-1`.
- Lệnh 2 báo `AccessDenied` (vì người dùng deploy không được quản lý user IAM).
- Lệnh 3 không báo lỗi quyền.
- Lệnh 4 báo `UnauthorizedOperation` (khẳng định quyền EC2 chỉ giới hạn tại `ap-southeast-1`).

*(Ghi lại mã `12` chữ số `Account` từ Lệnh 1 — bạn sẽ điền vào `aws_account_id` trong `terraform.tfvars` của các tầng `01`, `03`, `04`.)*

---

## 6. Cách lùi, gỡ lỗi hay gặp & lệnh huỷ riêng tầng này

### Gỡ lỗi hay gặp

| Thấy gì | Nguyên nhân | Cách xử lý |
|---|---|---|
| `aws sts get-caller-identity` in sai user (không phải `hue-rag-deploy`) | Quên `export AWS_PROFILE=hue-rag-deploy` ở cửa sổ terminal mới | Gõ lại `export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1 AWS_DEFAULT_REGION=ap-southeast-1`. |
| `InvalidClientTokenId` hoặc `Unable to locate credentials` | Dán thiếu ký tự Access Key hoặc Secret Key | Chạy lại `aws configure --profile hue-rag-deploy`; nếu vẫn sai, vào Console tạo key mới và xoá key cũ. |
| Dán JSON chính sách báo lỗi cú pháp | Copy thiếu dấu `{` đầu hoặc `}` cuối | Copy lại trọn vẹn file `deploy/01_nen_tang_va_bi_mat/iam/hue-rag-deploy-policy.json`. |
| Sau này chạy Terraform báo `AccessDenied` ở một action | Tài khoản có điều kiện bổ sung hoặc AWS đổi yêu cầu action | Ghi nguyên tên action (`dich-vu:TenThaoTac`); vào Root user → IAM → Policies → `HueRagDeployAccess` → Edit JSON để bổ sung. |

### Cách lùi / Huỷ riêng bước này
*(Lưu ý: CHỈ xoá user IAM `hue-rag-deploy` SAU KHI đã hoàn tất Guide 7 phá sạch hạ tầng, vì Guide 7 cần chính hồ sơ này để chạy lệnh xoá tài nguyên AWS.)*

1. **Khi không deploy nữa (làm bằng Root user trên AWS Console):**
   - IAM → Users → `hue-rag-deploy` → thẻ **Security credentials** → xoá Access key (nếu nghi lộ khoá, làm bước này **ngay lập tức**).
   - Xoá user `hue-rag-deploy` → xoá group `HueRagDeploy` → xoá 2 policy `HueRagDeployAccess` và `HueRagBootstrapIAMAccess`.
2. **Trên máy WSL:** mở `~/.aws/credentials` và `~/.aws/config`, xoá khối `[hue-rag-deploy]` và `[profile hue-rag-deploy]`.
3. **Trên OpenAI Platform:** vào project `hue-rag-deploy` → **API Keys** → xoá khoá (không dùng nút *Archive project* nếu còn muốn tái sử dụng tên project vì archive không hoàn tác được).
