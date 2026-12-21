document.addEventListener("DOMContentLoaded", () => {
    const wrongLabel = "Админпанель";
    const fixedLabel = "Админ-панель";

    if (document.title.includes(wrongLabel)) {
        document.title = document.title.replaceAll(wrongLabel, fixedLabel);
    }

    document
        .querySelectorAll("h1, .breadcrumb-item, .nav-sidebar .nav-link p")
        .forEach((el) => {
            if (el.textContent && el.textContent.includes(wrongLabel)) {
                el.childNodes.forEach((node) => {
                    if (node.nodeType === Node.TEXT_NODE && node.nodeValue.includes(wrongLabel)) {
                        node.nodeValue = node.nodeValue.replaceAll(wrongLabel, fixedLabel);
                    }
                });
            }
        });
});