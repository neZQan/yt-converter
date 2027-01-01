const form = document.getElementById("form");
const message = document.getElementById("message");
const button = document.getElementById("convert");
const list = document.getElementById("files");

function setMessage(text, isError = false) {
  message.textContent = text;
  message.className = isError ? "error" : "";
}

function formatSize(bytes) {
  return (bytes / 1024 / 1024).toFixed(1) + " MB";
}

async function loadFiles() {
  const files = await (await fetch("/api/files")).json();
  list.replaceChildren();
  if (!files.length) {
    const li = document.createElement("li");
    li.textContent = "ยังไม่มีไฟล์";
    list.append(li);
    return;
  }
  for (const f of files) {
    const li = document.createElement("li");
    const name = document.createElement("span");
    name.textContent = `[${f.type.toUpperCase()}] ${f.name} (${formatSize(f.size)})`;
    const a = document.createElement("a");
    a.href = "/download/" + encodeURIComponent(f.name);
    a.textContent = "ดาวน์โหลด";
    li.append(name, a);
    list.append(li);
  }
}

async function poll(jobId) {
  while (true) {
    const job = await (await fetch(`/api/status/${jobId}`)).json();
    if (job.status === "done") return job;
    if (job.status === "error" || job.error) throw new Error(job.error);
    await new Promise((r) => setTimeout(r, 1500));
  }
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  button.disabled = true;
  setMessage("กำลังแปลงไฟล์...");
  try {
    const res = await fetch("/api/convert", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        url: document.getElementById("url").value,
        format: document.getElementById("format").value,
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error);
    await poll(data.job_id);
    setMessage("แปลงเสร็จแล้ว! ดาวน์โหลดได้ด้านล่าง");
    await loadFiles();
  } catch (err) {
    setMessage(err.message || "เกิดข้อผิดพลาด", true);
  } finally {
    button.disabled = false;
  }
});

loadFiles();
