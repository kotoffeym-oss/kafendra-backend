document.addEventListener("DOMContentLoaded", () => {
    // 1. Исправление опечатки в Jazzmin и удаление служебных skip-ссылок
    const wrongLabel = "Админпанель";
    const fixedLabel = "Админ-панель";

    if (document.title.includes(wrongLabel)) {
        document.title = document.title.replaceAll(wrongLabel, fixedLabel);
    }

    document
        .querySelectorAll(
            "h1, .breadcrumb-item, .app-sidebar .nav-link, .app-sidebar .nav-link p, .sidebar-menu .nav-link p"
        )
        .forEach((el) => {
            if (el.textContent && el.textContent.includes(wrongLabel)) {
                el.childNodes.forEach((node) => {
                    if (node.nodeType === Node.TEXT_NODE && node.nodeValue.includes(wrongLabel)) {
                        node.nodeValue = node.nodeValue.replaceAll(wrongLabel, fixedLabel);
                    }
                });
            }
        });

    const SKIP_LINK_TEXTS = new Set([
        "Skip to main content",
        "Skip to navigation",
        "Перейти к основному содержимому",
        "Перейти к навигации",
    ]);

    function removeSkipLinks() {
        document.querySelectorAll(".skip-links, .skip-link").forEach((el) => el.remove());

        document.querySelectorAll('a[href^="#"]').forEach((link) => {
            const text = (link.textContent || "").trim();
            if (SKIP_LINK_TEXTS.has(text)) {
                const wrapper = link.closest(".skip-links");
                if (wrapper) {
                    wrapper.remove();
                } else {
                    link.remove();
                }
            }
        });
    }

    removeSkipLinks();
    window.addEventListener("load", removeSkipLinks);

    if (document.body && typeof MutationObserver !== "undefined") {
        const observer = new MutationObserver(() => {
            if (document.querySelector(".skip-links, .skip-link")) {
                removeSkipLinks();
            }
        });
        observer.observe(document.body, { childList: true, subtree: true });
        setTimeout(() => observer.disconnect(), 5000);
    }

    // 2. Автосжатие фото в браузере + контроль лимита одного файла и всего POST
    const MAX_FILE_BYTES = 5 * 1024 * 1024; // 5 МБ (как на бэкенде)
    const MAX_TOTAL_POST_BYTES = Math.floor(8.5 * 1024 * 1024); // 8.5 МБ (запас под прокси Amvera 10 МБ)
    const MAX_RAW_IMAGE_BYTES = 40 * 1024 * 1024; // не вешать браузер файлами > 40 МБ
    const MAX_IMAGE_DIM = 1600;
    const WEBP_QUALITY = 0.82;
    const COMPRESSIBLE_TYPES = new Set(["image/jpeg", "image/png", "image/webp", "image/bmp"]);

    let pendingCompressions = 0;

    function formatMB(bytes) {
        return (bytes / (1024 * 1024)).toFixed(2);
    }

    function setSubmitDisabled(form, disabled) {
        if (!form) return;
        form.querySelectorAll('button[type="submit"], input[type="submit"]').forEach((btn) => {
            btn.disabled = disabled;
        });
    }

    function setFieldHint(input, message, level) {
        const container = input.parentElement;
        if (!container) return;

        let hint = container.querySelector(".js-upload-hint");
        if (!message) {
            if (hint) hint.remove();
            return;
        }
        if (!hint) {
            hint = document.createElement("div");
            hint.className = "js-upload-hint small mt-1";
            input.insertAdjacentElement("afterend", hint);
        }

        hint.classList.remove("text-danger", "text-success", "text-muted");
        if (level === "error") {
            hint.classList.add("text-danger", "fw-semibold");
        } else if (level === "success") {
            hint.classList.add("text-success");
        } else {
            hint.classList.add("text-muted");
        }
        hint.textContent = message;
    }

    function showFormAlert(form, messages) {
        let box = form.querySelector(".js-upload-form-alert");
        if (!messages.length) {
            if (box) box.remove();
            return;
        }
        if (!box) {
            box = document.createElement("div");
            box.className = "js-upload-form-alert alert alert-danger mb-3";
            box.setAttribute("role", "alert");
            form.prepend(box);
        }

        box.innerHTML = "";
        const title = document.createElement("div");
        title.className = "fw-bold mb-1";
        title.textContent = "Невозможно отправить форму:";
        box.appendChild(title);

        const list = document.createElement("ul");
        list.className = "mb-0 ps-3";
        messages.forEach((msg) => {
            const li = document.createElement("li");
            li.textContent = msg;
            list.appendChild(li);
        });
        box.appendChild(list);

        box.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    function isImageFieldInput(input) {
        const accept = (input.getAttribute("accept") || "").toLowerCase();
        return accept.includes("image/");
    }

    function compressImageInBrowser(file) {
        return new Promise((resolve, reject) => {
            const objectUrl = URL.createObjectURL(file);
            const img = new Image();

            img.onload = () => {
                URL.revokeObjectURL(objectUrl);

                const width = img.naturalWidth || img.width;
                const height = img.naturalHeight || img.height;
                if (!width || !height) {
                    reject(new Error("Invalid image dimensions"));
                    return;
                }

                const scale = Math.min(1, MAX_IMAGE_DIM / width, MAX_IMAGE_DIM / height);
                const targetW = Math.max(1, Math.round(width * scale));
                const targetH = Math.max(1, Math.round(height * scale));

                const canvas = document.createElement("canvas");
                canvas.width = targetW;
                canvas.height = targetH;
                const ctx = canvas.getContext("2d");
                if (!ctx) {
                    reject(new Error("Canvas context unavailable"));
                    return;
                }
                ctx.drawImage(img, 0, 0, targetW, targetH);

                const baseName = file.name.replace(/\.[^.]+$/, "") || "image";

                const encode = (mime, quality) =>
                    new Promise((res) => canvas.toBlob(res, mime, quality));

                (async () => {
                    let blob = await encode("image/webp", WEBP_QUALITY);
                    let ext = "webp";
                    let outMime = "image/webp";

                    if (!blob || blob.type !== "image/webp") {
                        blob = await encode("image/jpeg", WEBP_QUALITY);
                        ext = "jpg";
                        outMime = "image/jpeg";
                    }

                    if (blob && blob.size > MAX_FILE_BYTES) {
                        const tighter = await encode(outMime, 0.65);
                        if (tighter && tighter.size < blob.size) {
                            blob = tighter;
                        }
                    }

                    if (!blob) {
                        reject(new Error("Blob encoding failed"));
                        return;
                    }

                    // Если исходник уже маленький и компактнее результата — оставляем как есть
                    if (scale === 1 && file.size <= MAX_FILE_BYTES && blob.size >= file.size) {
                        resolve(file);
                        return;
                    }

                    resolve(
                        new File([blob], `${baseName}.${ext}`, {
                            type: outMime,
                            lastModified: Date.now(),
                        })
                    );
                })().catch(reject);
            };

            img.onerror = () => {
                URL.revokeObjectURL(objectUrl);
                reject(new Error("Image decode failed"));
            };

            img.src = objectUrl;
        });
    }

    function validateFormUploads(form, showAlert) {
        if (!form) return true;

        const errors = [];
        let totalBytes = 0;

        form.querySelectorAll('input[type="file"]').forEach((input) => {
            if (input.disabled || !input.files || !input.files.length) return;

            Array.from(input.files).forEach((file) => {
                totalBytes += file.size;
                if (file.size > MAX_FILE_BYTES) {
                    const msg = `Файл «${file.name}» (${formatMB(file.size)} МБ) превышает лимит 5 МБ.`;
                    errors.push(msg);
                    setFieldHint(input, msg, "error");
                }
            });
        });

        if (totalBytes > MAX_TOTAL_POST_BYTES) {
            errors.push(
                `Общий размер файлов в форме (${formatMB(totalBytes)} МБ) превышает лимит ` +
                    `${formatMB(MAX_TOTAL_POST_BYTES)} МБ за одно сохранение. ` +
                    `Уменьшите размер файлов или добавляйте фотографии галереи частями (сначала сохраните часть, потом догрузите остальные).`
            );
        }

        if (showAlert) {
            showFormAlert(form, errors);
        } else if (!errors.length) {
            showFormAlert(form, []);
        }

        return errors.length === 0;
    }

    // Делегирование событий — работает и для динамически добавленных inline-строк галереи
    document.addEventListener("change", async (event) => {
        const input = event.target;
        if (!(input instanceof HTMLInputElement) || input.type !== "file") return;

        const form = input.closest("form");
        if (!input.files || !input.files.length) {
            setFieldHint(input, "", "");
            validateFormUploads(form, false);
            return;
        }

        const file = input.files[0];

        if (isImageFieldInput(input) && COMPRESSIBLE_TYPES.has(file.type)) {
            if (file.size > MAX_RAW_IMAGE_BYTES) {
                setFieldHint(
                    input,
                    `Файл слишком большой (${formatMB(file.size)} МБ) для обработки в браузере (максимум 40 МБ).`,
                    "error"
                );
                validateFormUploads(form, true);
                return;
            }

            pendingCompressions += 1;
            setSubmitDisabled(form, true);
            setFieldHint(input, `Сжимаем изображение (${formatMB(file.size)} МБ)…`, "muted");

            try {
                const compressed = await compressImageInBrowser(file);
                if (compressed !== file && typeof DataTransfer !== "undefined") {
                    const dt = new DataTransfer();
                    dt.items.add(compressed);
                    input.files = dt.files;
                    setFieldHint(
                        input,
                        `Сжато автоматически: ${formatMB(file.size)} МБ → ${formatMB(compressed.size)} МБ`,
                        "success"
                    );
                } else {
                    setFieldHint(input, "", "");
                }
            } catch {
                // Если файл битый/поддельный — оставляем исходник, его отсечёт валидатор Django
                setFieldHint(input, "", "");
            } finally {
                pendingCompressions = Math.max(0, pendingCompressions - 1);
                if (pendingCompressions === 0) {
                    setSubmitDisabled(form, false);
                }
            }
        } else {
            setFieldHint(input, "", "");
        }

        validateFormUploads(form, true);
    });

    document.addEventListener("submit", (event) => {
        const form = event.target;
        if (!(form instanceof HTMLFormElement)) return;
        if (!form.querySelector('input[type="file"]')) return;

        if (pendingCompressions > 0) {
            event.preventDefault();
            showFormAlert(form, [
                "Идёт автоматическое сжатие изображений — подождите 1–2 секунды и нажмите «Сохранить» ещё раз.",
            ]);
            return;
        }

        if (!validateFormUploads(form, true)) {
            event.preventDefault();
        }
    });
});