# Dashboard đơn hàng & doanh thu Shopify

## Chạy thử bằng Docker trên máy

Cần Docker Desktop đang chạy. Trong thư mục dự án, chạy:

```powershell
docker compose up --build -d
```

Mở http://127.0.0.1:8765/ để tạo admin key lần đầu. Key chỉ hiện một lần; hãy lưu trong trình quản lý mật khẩu. Khi quên key, chạy `docker compose exec dashboard python admin.py` trong terminal đáng tin cậy để tạo key mới và vô hiệu hóa key cùng phiên cũ. Khi chạy Python trực tiếp trên Windows, dùng `python admin.py` sau khi cài dependencies. Container tự khởi động lại bình thường và không cần nhập key để mở khóa hệ thống. Khởi tạo qua web chỉ dành cho local; trên VPS, tạo key bằng lệnh terminal trước khi mở truy cập.

Docker lưu dữ liệu trong volume `dashboard-data`; dữ liệu này tách biệt với `.dashboard` khi chạy Python trên Windows. Trên Linux trong container, thông tin kết nối lưu trong database không được mã hóa bằng DPAPI. Container không tự đọc file `.env` trên máy; cấu hình cửa hàng trong giao diện để thử kết nối.

Trong cấu hình production, `DASHBOARD_ENCRYPTION_KEY_FILE` chỉ tới khóa Fernet riêng dùng mã hóa thông tin kết nối store trong database. Cần sao lưu database và khóa này riêng biệt ở nơi an toàn; mất khóa sẽ không giải mã được thông tin kết nối. Báo cáo đơn hàng trong database không được mã hóa bởi cơ chế này.

Production trên VPS b6 dùng `compose.prod.yaml`, image GHCR được build bằng GitHub Actions, và cổng host `127.0.0.1:8767`. Dữ liệu nằm trong Docker volume; `.env` và `dashboard.key` nằm trong `~/apps/shop-app-tool` trên VPS và được giữ lại giữa các lần deploy. `.env` được tạo một lần từ GitHub Secret `ENV_FILE` nếu có, nếu không thì để trống. Không commit các tệp này.

Cloudflare Tunnel chuyển `shopify.b6-team.com` tới Nginx `https://127.0.0.1:443`. Nginx dùng chứng chỉ origin tự ký `/etc/ssl/certs/shopify-b6-origin.pem`, được cấu hình làm CA Pool trong route tunnel và kiểm tra TLS; khóa riêng ở `/etc/ssl/private/shopify-b6-origin.key`. Chứng chỉ này có thời hạn 365 ngày và cần được gia hạn trước khi hết hạn; sau khi thay chứng chỉ, kiểm tra lại CA Pool và kết nối tunnel. File mẫu Nginx: `deploy/nginx-shopify.conf`.

Để dừng, chạy `docker compose down` (dữ liệu trong volume vẫn được giữ). Compose này chỉ dành cho thử nghiệm trên máy. Để chạy sau reverse proxy HTTPS cần cấu hình riêng, bao gồm `DASHBOARD_PUBLIC_ORIGIN=https://ten-mien` và Nginx chuyển tiếp đúng Host; chưa được kiểm thử triển khai production.

## Tạo app trong Shopify Dev Dashboard

### 1. Tạo app cho cửa hàng

Đăng nhập [Shopify Dev Dashboard](https://dev.shopify.com/dashboard) bằng tài khoản có quyền phát triển app. Chọn **organization sở hữu cửa hàng**. Dashboard này dùng Client ID và Client secret để lấy token, nên app và store phải cùng organization. [Hướng dẫn xác thực của Shopify](https://shopify.dev/docs/apps/build/authentication-authorization/client-credentials-grant)

1. Chọn **Apps → Create app → Start from Dev Dashboard**.
2. Ở **App name**, nhập `Order & Revenue Reports` rồi bấm **Create**.
3. Vào **Versions → Create version** và điền các trường sau. [Hướng dẫn tạo phiên bản](https://shopify.dev/docs/apps/build/dev-dashboard/create-apps-using-dev-dashboard)

| Trường | Giá trị |
|---|---|
| App URL | `https://shopify.dev/apps/default-app-home` |
| Embed app in Shopify admin | Tắt nếu có tùy chọn này. Giao diện chạy trên máy của bạn. |
| Redirect URLs | Để trống với cách xác thực bằng Client ID và Client secret. |
| Webhooks API version | Chọn `2026-10` nếu có. Phiên bản dùng để đọc Admin API được cấu hình riêng bằng `SHOPIFY_API_VERSION` trong `.env`. |

### 2. Chọn quyền đọc (scopes)

Trong **Access → Scopes**, dán dòng dưới đây hoặc tìm và chọn lần lượt bốn quyền:

```text
read_orders,read_reports,read_shopify_payments_accounts,read_shopify_payments_payouts
```

| Scope | Dashboard dùng để làm gì |
|---|---|
| `read_orders` | Đọc tổng giá, nguồn đơn, trạng thái thanh toán, hủy, hoàn tiền và xử lý giao hàng. Mặc định đọc được đơn tạo trong 60 ngày gần nhất. |
| `read_reports` | Đọc chi phí Shop Campaigns qua ShopifyQL. Truy vấn này còn yêu cầu quyền dữ liệu khách hàng được bảo vệ cấp 2. [Điều kiện của ShopifyQL](https://shopify.dev/docs/api/admin-graphql/latest/queries/shopifyqlQuery) |
| `read_shopify_payments_accounts` | Đọc tài khoản Shopify Payments của cửa hàng để truy cập dữ liệu đối soát. |
| `read_shopify_payments_payouts` | Đọc giao dịch, phí xử lý và tiền ròng trong Shopify Payments. Nếu cài bằng tài khoản nhân viên, kiểm tra thêm quyền **View payouts**. [Quyền xem giao dịch](https://shopify.dev/docs/api/admin-graphql/latest/objects/ShopifyPaymentsBalanceTransaction) |

**Nếu cần xem từng đơn cũ hơn 60 ngày**, thêm `read_all_orders` vào cùng danh sách và giữ `read_orders`. App tạo trong organization của người bán để dùng cho store cùng organization có thể thêm quyền này trực tiếp. [Quyền truy cập lịch sử đơn](https://shopify.dev/docs/api/usage/access-scopes#orders-permissions)

### 3. Release, cài app và lấy Client ID, Client secret

1. Bấm **Release**. Nếu muốn đặt tên phiên bản, nhập `v1`.
2. Mở trang tổng quan của app, tìm **Installs → Install app**, chọn đúng cửa hàng có đơn cần theo dõi và bấm **Install**. Nếu theo dõi nhiều store cùng organization, cài app lên từng store. Khi bổ sung scope sau này, release phiên bản mới rồi chấp thuận quyền mới trên từng store. [Hướng dẫn cài app](https://help.shopify.com/en/manual/apps/install-setup-apps)
3. Trong **Dev Dashboard → Apps → Order & Revenue Reports → Settings → Credentials**, sao chép **Client ID** vào `SHOPIFY_CLIENT_ID` và **Client secret** vào `SHOPIFY_CLIENT_SECRET` của file `.env` ở bước cài đặt bên dưới.
4. Điền tên miền gốc của cửa hàng vào `SHOPIFY_SHOP_DOMAIN`, ví dụ `ten-shop.myshopify.com`. Để trống `SHOPIFY_ACCESS_TOKEN` để tool tự lấy token qua proxy đã cấu hình.

## Cài đặt trên Windows

Cần Git, Python 3.12 trở lên và một HTTP proxy hỗ trợ CONNECT có username/password. Mở PowerShell rồi chạy:

```powershell
git clone https://github.com/linhlghihi/SHOP_APP_TOOL.git
cd SHOP_APP_TOOL
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dashboard.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Điền các dòng sau bằng thông tin của cửa hàng rồi lưu file:

```dotenv
SHOPIFY_SHOP_DOMAIN=ten-shop.myshopify.com
SHOPIFY_CLIENT_ID=client-id-cua-app
SHOPIFY_CLIENT_SECRET=client-secret-cua-app
SHOPIFY_ACCESS_TOKEN=
PROXY_URL=http://username:password@host:port
```

## Kiểm tra và mở dashboard

```powershell
.\.venv\Scripts\python.exe shopify_tool.py check
.\.venv\Scripts\python.exe shopify_tool.py auth
.\.venv\Scripts\python.exe admin.py
.\.venv\Scripts\python.exe dashboard.py
```

Mở [dashboard trên máy](http://127.0.0.1:8765/) và giữ cửa sổ PowerShell đang chạy. Store trong `.env` sẽ xuất hiện ở bộ lọc. Để thêm store, vào **Cửa hàng → Thêm cửa hàng → Kiểm tra kết nối → Lưu cửa hàng**. Nhấn `Ctrl+C` để dừng. Lần sau chỉ cần chạy lại lệnh cuối từ thư mục dự án.

Nếu xác minh TLS báo lỗi chứng chỉ, đặt `SHOPIFY_CA_BUNDLE` thành đường dẫn tuyệt đối đến bộ chứng chỉ gốc PEM tin cậy. Khi proxy lỗi, tool dừng truy cập Shopify.

## Cách đọc báo cáo

Giao diện dùng ngày tạo đơn và múi giờ đang chọn. Thẻ doanh thu và biểu đồ cộng
tiền đã thu sau hoàn tiền và phí giao dịch của các đơn đã thanh toán đủ. Đơn đã hủy,
hoàn toàn bộ, chưa trả đủ hoặc đơn thử nghiệm đóng góp 0. Tiền thu qua Shop Cash
được khớp theo từng giao dịch của đơn, kể cả khi Shopify gộp nhiều đơn trong một
khoản ghi có. Các dòng điều chỉnh thuế trong payout được hiển thị riêng khi có.
Nếu chưa đủ phí, thẻ ghi tạm tính và cho biết mức độ đối soát. Chi tiêu campaign
lấy từ ShopifyQL theo kỳ, trước khi đối chiếu hóa đơn. Phí theo từng đơn không được
suy ra bằng cách chia đều.

Máy chủ chỉ lắng nghe trên loopback. Trình duyệt gọi máy chủ cục bộ, còn mọi lần
lấy token và đọc Shopify đều qua `ShopifyClient` với proxy bắt buộc. Các store
bổ sung và bản báo cáo đã đọc nằm trong `.dashboard/local.db` trên máy này.
Trên Windows, thông tin kết nối bổ sung được mã hóa bằng DPAPI của tài khoản đang chạy.
Bản báo cáo được dùng lại trong 5 phút. Bấm nút đồng bộ để lấy dữ liệu mới ngay.
Nếu kết nối lỗi, màn hình ghi rõ thời điểm của bản đã lưu cho cùng kỳ nếu có.

## Shopify API tool — bat buoc proxy

Python 3.12+; khong can cai thu vien ngoai.

## Cau hinh

Proxy da duoc luu trong `.env` (bi loai khoi Git). Dien:

- `SHOPIFY_SHOP_DOMAIN`: ten mien `your-store.myshopify.com`, khong co `https://`.
- `SHOPIFY_CLIENT_ID` va `SHOPIFY_CLIENT_SECRET`.
- Hoac `SHOPIFY_ACCESS_TOKEN` neu da co token (uu tien hon client credentials).
- `SHOPIFY_CA_BUNDLE` (tuy chon): duong dan den bo chung chi goc PEM tin cay. De trong de dung kho chung chi cua he thong.

App phai duoc cai vao shop va duoc cap cac scopes can thiet. Client credentials
voi client secret chi ap dung khi app va shop thuoc cung Shopify organization.
Token duoc giu trong RAM va lay lai theo `expires_in`; khong ghi token ra file/log.
Moi lan chay CLI moi se lay token moi neu khong cau hinh token san.

Tai lieu: https://shopify.dev/docs/apps/build/authentication-authorization/client-credentials-grant

## Su dung

```powershell
python shopify_tool.py check
python shopify_tool.py auth
python shopify_tool.py query your-query.graphql --variables variables.json
python -m unittest -v
```

`check` chi kiem tra cau hinh, khong kiem tra proxy online hay quyen Shopify.
`auth` lay token qua proxy khi dung client credentials; neu dung token san thi
chi kiem tra token da cau hinh. Lenh `query` gui GraphQL file do ban cung cap;
co the chay ca query va mutation tuy noi dung file va quyen app.
Ket qua query in ra stdout co the chua du lieu don hang/khach hang.

## Proxy fail-closed

- Chi ho tro HTTP proxy co username/password, tunnel CONNECT toi Shopify:443.
- Tat ca OAuth va GraphQL deu mo socket toi proxy; TLS xac minh hostname Shopify.
- Khong dung `NO_PROXY`, `HTTP_PROXY`, `HTTPS_PROXY` cua he thong.
- Thieu/sai proxy, proxy chet, loi TLS, timeout: dung voi exit code 1.
- Khong follow redirect, khong retry, khong fallback truc tiep.
- Chi chap nhan domain `*.myshopify.com`; khong co URL tuy y tu CLI.

Cam ket nay ap dung cho luong mang cua tool nay; khong phai firewall cho cac
ung dung hay script khac tren may. Neu proxy cung cap la SOCKS thay vi HTTP CONNECT,
tool se dung; khong tu doi giao thuc hay truy cap truc tiep.

Tests chi dung mock, khong goi mang ngoai.
