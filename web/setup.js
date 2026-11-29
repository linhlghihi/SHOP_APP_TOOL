const form = document.getElementById("setupForm");
const error = document.getElementById("setupError");
let adminKey = "";

async function post(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: {"Content-Type": "application/json", "X-Report-UI": "1"},
    body: JSON.stringify(body)
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Không thể hoàn tất yêu cầu.");
  return result;
}

form.addEventListener("submit", async event => {
  event.preventDefault();
  const button = form.querySelector("button");
  button.disabled = true;
  error.textContent = "";
  try {
    const result = await post("/api/setup", {name: form.elements.name.value});
    adminKey = result.key;
    document.getElementById("adminKey").textContent = adminKey;
    document.getElementById("setupTitle").textContent = "Lưu admin key";
    document.getElementById("setupDescription").textContent = "Bạn cần key này để đăng nhập.";
    form.hidden = true;
    document.getElementById("keyResult").hidden = false;
  } catch (err) {
    error.textContent = err.message;
    button.disabled = false;
  }
});

document.getElementById("copyKey").addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(adminKey); }
  catch { error.textContent = "Không thể sao chép tự động. Hãy chọn và sao chép key."; }
});
document.getElementById("savedKey").addEventListener("change", event => {
  document.getElementById("continue").disabled = !event.target.checked;
});
document.getElementById("continue").addEventListener("click", async event => {
  event.currentTarget.disabled = true;
  try {
    await post("/api/login", {key: adminKey});
    adminKey = "";
    window.location.assign("/");
  } catch (err) {
    error.textContent = err.message;
    event.currentTarget.disabled = false;
  }
});
