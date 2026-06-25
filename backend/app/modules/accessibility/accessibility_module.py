import re
from bs4 import BeautifulSoup

from app.modules.base import BaseModule, ModuleResult
from app.utils.http import build_http_client

ARIA_ROLES = [
    "button", "link", "checkbox", "radio", "textbox", "combobox",
    "listbox", "menu", "menuitem", "dialog", "alert", "alertdialog",
    "tab", "tablist", "tabpanel", "tree", "treegrid", "grid",
    "navigation", "main", "banner", "contentinfo", "complementary",
    "search", "form", "region", "article", "section",
]


class AccessibilityModule(BaseModule):
    name = "accessibility"

    async def run(self, url: str, context: dict = None) -> ModuleResult:
        result = ModuleResult(module=self.name, success=True)

        try:
            async with build_http_client(timeout=20) as client:
                resp = await client.get(url)
                html = resp.text
        except Exception as e:
            result.success = False
            result.error = str(e)
            return result

        soup = BeautifulSoup(html, "lxml")

        # Images without ALT
        all_imgs = soup.find_all("img")
        imgs_no_alt = [img for img in all_imgs if img.get("alt") is None]
        imgs_empty_alt_decorative = [img for img in all_imgs if img.get("alt") == ""]

        # Form inputs without labels
        inputs = soup.find_all("input")
        inputs_no_label = []
        for inp in inputs:
            if inp.get("type") in ("hidden", "submit", "button", "reset", "image"):
                continue
            inp_id = inp.get("id")
            has_label = False
            if inp_id:
                label = soup.find("label", attrs={"for": inp_id})
                has_label = bool(label)
            if not has_label:
                aria_label = inp.get("aria-label") or inp.get("aria-labelledby") or inp.get("placeholder")
                has_label = bool(aria_label)
            if not has_label:
                inputs_no_label.append(inp)

        # Buttons without accessible text
        buttons = soup.find_all("button")
        buttons_no_text = []
        for btn in buttons:
            text = btn.get_text(strip=True)
            aria_label = btn.get("aria-label") or btn.get("aria-labelledby")
            has_img = btn.find("img", alt=True)
            if not text and not aria_label and not has_img:
                buttons_no_text.append(btn)

        # Links without text
        links = soup.find_all("a")
        links_no_text = []
        for link in links:
            text = link.get_text(strip=True)
            aria_label = link.get("aria-label") or link.get("aria-labelledby")
            has_img_with_alt = link.find("img", alt=lambda v: v and v.strip())
            if not text and not aria_label and not has_img_with_alt:
                links_no_text.append(link)

        # Heading structure
        headings = []
        for level in range(1, 7):
            for h in soup.find_all(f"h{level}"):
                headings.append({"level": level, "text": h.get_text(strip=True)[:80]})

        heading_issues = self._check_heading_structure(headings)

        # ARIA issues
        aria_issues = self._check_aria(soup)

        # Tab index issues
        tabindex_elements = soup.find_all(attrs={"tabindex": True})
        positive_tabindex = [e for e in tabindex_elements if
                             e.get("tabindex", "0").isdigit() and int(e.get("tabindex", "0")) > 0]

        # Language
        html_tag = soup.find("html")
        has_lang = bool(html_tag and html_tag.get("lang"))

        # Skip links
        has_skip_link = bool(soup.find("a", href="#main") or soup.find("a", href="#content") or
                             soup.find("a", string=re.compile(r"skip|pular", re.I)))

        # Main landmark
        has_main = bool(soup.find("main") or soup.find(attrs={"role": "main"}))

        # Issues
        if imgs_no_alt:
            result.add_issue("A11Y_IMG_NO_ALT",
                f"{len(imgs_no_alt)} imagem(ns) sem atributo ALT",
                "high", "accessibility",
                "Imagens sem ALT são inacessíveis para usuários com deficiência visual.",
                "Falha WCAG 2.1 Critério 1.1.1 (Nível A).",
                "Adicione ALT descritivo. Para imagens decorativas use alt=''.",
                '<img src="logo.png" alt="Logo da empresa">',
                "medium",
                "https://www.w3.org/WAI/WCAG21/Understanding/non-text-content.html",
                affected_count=len(imgs_no_alt))

        if inputs_no_label:
            result.add_issue("A11Y_INPUT_NO_LABEL",
                f"{len(inputs_no_label)} campo(s) de formulário sem label",
                "high", "accessibility",
                "Campos de formulário sem label são inacessíveis para leitores de tela.",
                "Falha WCAG 2.1 Critério 1.3.1 e 4.1.2 (Nível A).",
                "Associe um <label> a cada campo ou use aria-label.",
                '<label for="nome">Nome:</label>\n<input type="text" id="nome">',
                "medium",
                "https://www.w3.org/WAI/WCAG21/Understanding/labels-or-instructions.html",
                affected_count=len(inputs_no_label))

        if buttons_no_text:
            result.add_issue("A11Y_BUTTON_NO_TEXT",
                f"{len(buttons_no_text)} botão(ões) sem texto acessível",
                "high", "accessibility",
                "Botões sem texto acessível não podem ser operados por leitores de tela.",
                "Falha WCAG 2.1 Critério 4.1.2 (Nível A).",
                "Adicione texto ao botão ou use aria-label.",
                '<button aria-label="Fechar menu">✕</button>',
                "low",
                affected_count=len(buttons_no_text))

        if links_no_text:
            result.add_issue("A11Y_LINK_NO_TEXT",
                f"{len(links_no_text)} link(s) sem texto acessível",
                "high", "accessibility",
                "Links sem texto não podem ser lidos por tecnologias assistivas.",
                "Falha WCAG 2.1 Critério 2.4.4 (Nível A).",
                "Adicione texto ao link ou aria-label descritivo.",
                affected_count=len(links_no_text))

        if heading_issues:
            for issue in heading_issues:
                result.add_issue("A11Y_HEADING_STRUCTURE",
                    issue, "medium", "accessibility",
                    "Estrutura de headings incorreta prejudica navegação por leitores de tela.",
                    "Falha WCAG 2.1 Critério 1.3.1.",
                    "Use headings em ordem sequencial (H1 → H2 → H3). Não pule níveis.")

        if not has_lang:
            result.add_issue("A11Y_NO_LANG",
                "Idioma não declarado no HTML",
                "medium", "accessibility",
                "Sem lang, leitores de tela não pronunciam corretamente o texto.",
                "Falha WCAG 2.1 Critério 3.1.1 (Nível A).",
                'Adicione lang="pt-BR" ao elemento <html>.',
                '<html lang="pt-BR">')

        if not has_main:
            result.add_issue("A11Y_NO_MAIN_LANDMARK",
                "Landmark <main> ausente",
                "medium", "accessibility",
                "Sem <main>, leitores de tela não conseguem navegar diretamente ao conteúdo principal.",
                "Falha WCAG 2.1 Critério 1.3.6.",
                "Envolva o conteúdo principal com <main>.",
                "<main><!-- conteúdo principal --></main>")

        if positive_tabindex:
            result.add_issue("A11Y_POSITIVE_TABINDEX",
                f"{len(positive_tabindex)} elemento(s) com tabindex positivo",
                "medium", "accessibility",
                "tabindex positivo altera a ordem natural de tabulação.",
                "Confunde usuários de teclado. Má prática de acessibilidade.",
                "Use tabindex='0' para incluir elemento na ordem natural ou tabindex='-1' para focar via JS.",
                affected_count=len(positive_tabindex))

        result.data = {
            "images_no_alt": len(imgs_no_alt),
            "inputs_no_label": len(inputs_no_label),
            "buttons_no_text": len(buttons_no_text),
            "links_no_text": len(links_no_text),
            "heading_structure": headings[:20],
            "heading_issues": heading_issues,
            "has_lang": has_lang,
            "has_main_landmark": has_main,
            "has_skip_link": has_skip_link,
            "aria_issues": aria_issues,
            "positive_tabindex_count": len(positive_tabindex),
            "total_issues": len(result.issues),
        }

        score = 100.0
        score -= min(len(imgs_no_alt) * 3, 20)
        score -= min(len(inputs_no_label) * 5, 20)
        score -= min(len(buttons_no_text) * 3, 10)
        score -= min(len(links_no_text) * 3, 10)
        if not has_lang:
            score -= 10
        if not has_main:
            score -= 5
        result.score = max(0.0, min(100.0, round(score, 1)))

        return result

    def _check_heading_structure(self, headings: list) -> list[str]:
        issues = []
        if not headings:
            return issues
        levels = [h["level"] for h in headings]
        if levels[0] != 1:
            issues.append(f"Página não começa com H1 (começa com H{levels[0]})")
        for i in range(1, len(levels)):
            if levels[i] > levels[i - 1] + 1:
                issues.append(f"Salto de H{levels[i-1]} para H{levels[i]} na estrutura de headings")
        return issues[:5]

    def _check_aria(self, soup) -> list[str]:
        issues = []
        for role in soup.find_all(attrs={"role": True}):
            role_val = role.get("role", "").lower()
            if role_val not in ARIA_ROLES and role_val not in ("presentation", "none"):
                issues.append(f"Role ARIA inválido: '{role_val}'")
        return issues[:5]
