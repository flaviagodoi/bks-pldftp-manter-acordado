"""
Visita o Painel PLD/FTP com um navegador de verdade (Playwright) para o Streamlit não colocar o app para dormir.
- Se o app estiver dormindo, clica em "Yes, get this app back up!" e espera ele subir.
- Confere se a tela de login do painel apareceu. Se não aparecer, termina com erro
  (o GitHub manda um e-mail avisando que a execução falhou).
A abertura da tela de login também faz o painel consultar o Supabase, o que mantém o banco ativo.
"""
import os
import sys
import time

from playwright.sync_api import sync_playwright

URL = os.environ.get("APP_URL", "https://bks-pldftp.streamlit.app/")
TEXTO_LOGIN = "Acesso ao Painel PLD/FTP"
TEXTO_BOTAO_ACORDAR = "get this app back up"
ESPERA_MAXIMA_SEG = int(os.environ.get("ESPERA_MAXIMA_SEG", "240"))


def tela_de_login_visivel(page) -> bool:
    """O painel roda dentro de um iframe; procura o título da tela de login em todos os frames."""
    for frame in page.frames:
        try:
            if frame.get_by_text(TEXTO_LOGIN, exact=False).count() > 0:
                return True
        except Exception:
            pass
    return False


def clicar_botao_acordar(page) -> bool:
    """Procura o botão de acordar o app (na página principal ou em algum frame) e clica."""
    for frame in page.frames:
        try:
            botao = frame.get_by_role("button", name=TEXTO_BOTAO_ACORDAR, exact=False)
            if botao.count() > 0:
                botao.first.click()
                return True
            botao = frame.get_by_text(TEXTO_BOTAO_ACORDAR, exact=False)
            if botao.count() > 0:
                botao.first.click()
                return True
        except Exception:
            pass
    return False


def main() -> int:
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        page = navegador.new_page(viewport={"width": 1280, "height": 900})
        print(f"Abrindo {URL} ...")
        page.goto(URL, wait_until="domcontentloaded", timeout=90_000)

        inicio = time.time()
        acordou = False
        while time.time() - inicio < ESPERA_MAXIMA_SEG:
            if tela_de_login_visivel(page):
                tempo = int(time.time() - inicio)
                if acordou:
                    print(f"OK: o app estava dormindo, foi acordado e a tela de login apareceu em {tempo}s.")
                else:
                    print(f"OK: o app já estava acordado (tela de login em {tempo}s).")
                # Fica alguns segundos na página para o Streamlit registrar a visita
                page.wait_for_timeout(15_000)
                navegador.close()
                return 0
            if not acordou and clicar_botao_acordar(page):
                acordou = True
                print("O app estava dormindo: botão de acordar clicado. Aguardando o app subir...")
            page.wait_for_timeout(5_000)

        page.screenshot(path="falha_manter_acordado.png", full_page=True)
        print(f"ERRO: a tela de login não apareceu em {ESPERA_MAXIMA_SEG}s. Veja o print anexado à execução.")
        navegador.close()
        return 1


if __name__ == "__main__":
    sys.exit(main())
