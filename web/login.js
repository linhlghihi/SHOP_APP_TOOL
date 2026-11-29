document.getElementById("toggleKey").addEventListener("click", event => {
  const input = document.getElementById("key");
  const visible = input.type === "password";
  input.type = visible ? "text" : "password";
  event.currentTarget.textContent = visible ? "Ẩn" : "Hiện";
  event.currentTarget.setAttribute("aria-label", visible ? "Ẩn admin key" : "Hiện admin key");
  event.currentTarget.setAttribute("aria-pressed", String(visible));
});
document.getElementById("loginForm").addEventListener("submit", async event => {
  event.preventDefault();
  const form = event.currentTarget;
  const button = form.querySelector('button[type="submit"]');
  const label = button.querySelector(".login-button-label");
  const status = document.getElementById("loginStatus");
  const error = document.getElementById("loginError");
  button.disabled = true;
  button.classList.add("is-loading");
  form.setAttribute("aria-busy", "true");
  label.textContent = "Đang đăng nhập…";
  status.textContent = "Đang đăng nhập, vui lòng chờ.";
  error.textContent = "";
  try {
    const response = await fetch("/api/login", {
      method: "POST",
      headers: {"Content-Type": "application/json", "X-Report-UI": "1"},
      body: JSON.stringify({key: form.key.value})
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Không thể đăng nhập.");
    window.location.assign("/");
  } catch (err) {
    error.textContent = err.message || "Không thể kết nối máy chủ.";
    button.disabled = false;
    button.classList.remove("is-loading");
    form.removeAttribute("aria-busy");
    label.textContent = "Đăng nhập";
    status.textContent = "";
  }
});
