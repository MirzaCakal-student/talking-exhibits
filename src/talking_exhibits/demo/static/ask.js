// Page transitions: the detail on a card grows into the banner of its exhibit, and back.
function cardFigure(url) {
    const path = url && new URL(url).pathname;
    const card = Array.from(document.querySelectorAll("[data-card]")).find((link) => link.pathname === path);
    return card?.querySelector(".figure");
}
window.addEventListener("pageswap", (event) => {
    const figure = event.viewTransition && cardFigure(event.activation?.entry?.url);
    if (figure) figure.style.viewTransitionName = "exhibit-figure";
});
window.addEventListener("pagereveal", (event) => {
    const figure = event.viewTransition && cardFigure(window.navigation?.activation?.from?.url);
    if (!figure) return;
    figure.style.viewTransitionName = "exhibit-figure";
    event.viewTransition.finished.finally(() => { figure.style.viewTransitionName = ""; });
});
// A page restored from the back/forward cache still carries the name set in pageswap.
window.addEventListener("pageshow", (event) => {
    if (!event.persisted) return;
    for (const figure of document.querySelectorAll("[data-card] .figure")) figure.style.viewTransitionName = "";
});

// The light behind the homepage headline follows the pointer.
const hero = document.querySelector(".hero");
if (hero && matchMedia("(hover: hover) and (prefers-reduced-motion: no-preference)").matches) {
    hero.addEventListener("pointermove", (event) => {
        const box = hero.getBoundingClientRect();
        hero.style.setProperty("--light-x", `${event.clientX - box.left}px`);
        hero.style.setProperty("--light-y", `${event.clientY - box.top}px`);
    });
}

// Exhibit search
const search = document.querySelector("#exhibit-search");
if (search) {
    const normalize = (text) => text.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replaceAll("đ", "d");
    const rows = Array.from(document.querySelectorAll("[data-exhibit]"), (node) => ({
        node, text: normalize(node.dataset.search),
    }));
    const topics = document.querySelectorAll("[data-topic]");
    const count = document.querySelector("#result-count");
    const empty = document.querySelector("#no-results");
    search.closest(".search-tools").hidden = false;
    const filter = () => {
        const terms = normalize(search.value.trim()).split(/\s+/);
        let visible = 0;
        for (const row of rows) {
            row.node.hidden = !terms.every((term) => row.text.includes(term));
            if (!row.node.hidden) visible++;
        }
        for (const topic of topics) topic.hidden = !topic.querySelector("[data-exhibit]:not([hidden])");
        count.textContent = visible;
        empty.hidden = visible !== 0;
    };
    search.addEventListener("input", filter);
    window.addEventListener("pageshow", filter);
    filter();
}

// Posters
const printButton = document.querySelector("#print");
if (printButton) {
    printButton.hidden = false;
    printButton.addEventListener("click", () => window.print());
}

// Answer position in the exhibit text. Answers and passages are verbatim quotes, and a
// passage joins paragraphs with one space, so offsets are counted over the joined text.
const paragraphs = Array.from(document.querySelectorAll("#exhibit-text p"), (node) => ({node, text: node.textContent}));
const fullText = paragraphs.map((paragraph) => paragraph.text).join(" ");

function findAnswer(answer, passage) {
    const start = passage ? fullText.indexOf(passage) : -1;
    if (start === -1) return null;
    // Prefer a whole-word match, so "30" is not marked inside "2030".
    const isWord = (char) => /[\p{L}\p{N}]/u.test(char || "");
    let at = passage.indexOf(answer);
    for (let i = at; i !== -1; i = passage.indexOf(answer, i + 1)) {
        if (!isWord(passage[i - 1]) && !isWord(passage[i + answer.length])) {
            at = i;
            break;
        }
    }
    if (at === -1) return null;
    return {passage: [start, start + passage.length], answer: [start + at, start + at + answer.length]};
}

function markText(found) {
    let offset = 0;
    for (const {node, text} of paragraphs) {
        const base = offset;
        offset += text.length + 1;
        if (!found) {
            node.textContent = text;
            continue;
        }
        const cuts = [0, text.length];
        for (const point of [...found.passage, ...found.answer]) {
            if (point > base && point < base + text.length) cuts.push(point - base);
        }
        cuts.sort((a, b) => a - b);
        const inside = (range, from) => base + from >= range[0] && base + from < range[1];
        node.replaceChildren(...cuts.slice(1).map((end, i) => {
            const part = text.slice(cuts[i], end);
            if (!part || !inside(found.passage, cuts[i])) return part;
            const element = document.createElement(inside(found.answer, cuts[i]) ? "mark" : "span");
            element.className = element.localName === "mark" ? "answer-mark" : "passage-mark";
            element.textContent = part;
            return element;
        }));
    }
}

// Questions
const form = document.querySelector("#ask-form");
if (form) {
    const question = document.querySelector("#question");
    const button = form.querySelector('button[type="submit"]');
    const suggestions = form.querySelectorAll(".suggestion");
    const feedback = document.querySelector("#feedback");
    const label = document.querySelector("#answer-label");
    const message = document.querySelector("#message");
    const hint = document.querySelector("#hint");
    const showButton = document.querySelector("#show-answer");
    const retryButton = document.querySelector("#retry");

    function showMessage(status, text, passage, canRetry = false) {
        const found = status === "answer" ? findAnswer(text, passage) : null;
        markText(found);
        feedback.hidden = false;
        feedback.dataset.state = status;
        label.textContent = form.dataset[status + "Title"] || "";
        message.textContent = text;
        hint.textContent = status === "refuse" ? form.dataset.refuseHint : found ? form.dataset.answerHint : "";
        showButton.hidden = !found;
        retryButton.hidden = !canRetry;
        feedback.scrollIntoView({block: "nearest"});
    }

    function setBusy(busy) {
        form.setAttribute("aria-busy", String(busy));
        question.readOnly = busy;
        button.disabled = busy;
        for (const suggestion of suggestions) suggestion.disabled = busy;
    }

    form.hidden = false;
    for (const suggestion of suggestions) {
        suggestion.addEventListener("click", () => {
            question.value = suggestion.textContent.trim();
            form.requestSubmit();
        });
    }
    question.addEventListener("keydown", (event) => {
        if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
            event.preventDefault();
            form.requestSubmit();
        }
    });
    retryButton.addEventListener("click", () => form.requestSubmit());
    showButton.addEventListener("click", () => {
        const mark = document.querySelector("#exhibit-text mark");
        const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
        mark.tabIndex = -1;
        mark.focus({preventScroll: true});
        mark.scrollIntoView({block: "center", behavior: reduced ? "auto" : "smooth"});
    });
    // The localized message replaces the browser's own bubble for an empty question.
    form.noValidate = true;
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (button.disabled) return;
        const text = question.value.trim();
        if (!text) {
            showMessage("error", form.dataset.empty);
            question.focus();
            return;
        }

        setBusy(true);
        showMessage("loading", form.dataset.loading);
        try {
            const response = await fetch(form.dataset.endpoint + "?evidence=true", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({question: text}),
            });
            const result = await response.json();
            if (typeof result.message !== "string" ||
                !(response.ok ? ["answer", "refuse"].includes(result.status) : result.status === "error")) {
                throw new Error("Unexpected response");
            }
            showMessage(result.status, result.message, result.evidence, result.status === "error");
        } catch {
            showMessage("error", form.dataset.error, null, true);
        } finally {
            setBusy(false);
        }
    });
}
