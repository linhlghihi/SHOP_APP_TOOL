# Dashboard đơn hàng & doanh thu Shopify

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

App phải được cài vào shop. Để dùng Client ID và Client secret, app và shop phải thuộc cùng organization. Cấp các quyền đọc `read_orders`, `read_reports`, `read_shopify_payments_accounts` và `read_shopify_payments_payouts`. Thêm `read_all_orders` nếu cần xem đơn cũ hơn 60 ngày.

## Kiểm tra và mở dashboard

```powershell
.\.venv\Scripts\python.exe shopify_tool.py check
.\.venv\Scripts\python.exe shopify_tool.py auth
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
