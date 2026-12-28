import json
import re
from pathlib import Path

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, sync_playwright

from leitor_poemas import (
    PASTA_LIVROS,
    PASTA_POEMAS,
    URL_ATELIE,
    TextoObra,
    carregar_livros,
    carregar_poemas,
)

ARQUIVO_HISTORICO = Path("dados") / "cadastrados.json"
ATRASO_ENTRE_ACOES_MS = 500
VELOCIDADE_DIGITACAO_POEMA_MS = 45
VELOCIDADE_DIGITACAO_LIVRO_MS = 10


def chave_obra(obra: TextoObra) -> str:
    return f"{obra.tipo}:{obra.caminho.name}"


def carregar_historico() -> set[str]:
    if not ARQUIVO_HISTORICO.exists():
        return set()
    try:
        dados = json.loads(ARQUIVO_HISTORICO.read_text(encoding="utf-8"))
        return set(dados) if isinstance(dados, list) else set()
    except (json.JSONDecodeError, OSError):
        return set()


def salvar_historico(cadastrados: set[str]) -> None:
    ARQUIVO_HISTORICO.parent.mkdir(parents=True, exist_ok=True)
    ARQUIVO_HISTORICO.write_text(
        json.dumps(sorted(cadastrados), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def cadastrar_poema(pagina: Page, obra: TextoObra) -> None:
    """Abre o modal de novo poema, preenche título e versos e salva como rascunho."""
    pagina.get_by_role(
        "button", name=re.compile(r"^\+\s*novo poema$", re.IGNORECASE)
    ).click()

    campo_titulo = pagina.locator("#poema-titulo")
    campo_conteudo = pagina.locator("#poema-conteudo")
    botao_salvar = pagina.get_by_role(
        "button", name=re.compile(r"^salvar rascunho$", re.IGNORECASE)
    )

    campo_titulo.wait_for(state="visible")
    campo_titulo.click()
    campo_titulo.press_sequentially(
        obra.titulo, delay=VELOCIDADE_DIGITACAO_POEMA_MS, timeout=0
    )

    campo_conteudo.scroll_into_view_if_needed()
    campo_conteudo.click()
    campo_conteudo.press_sequentially(
        obra.texto, delay=VELOCIDADE_DIGITACAO_POEMA_MS, timeout=0
    )

    botao_salvar.scroll_into_view_if_needed()
    botao_salvar.click()

    campo_titulo.wait_for(state="hidden", timeout=15000)


def cadastrar_livro(pagina: Page, obra: TextoObra) -> None:
    """Cria o livro (se ainda não existir) e cadastra o conteúdo como capítulo rascunho."""
    padrao_titulo = re.compile(rf"^\s*{re.escape(obra.titulo)}\s*$")
    card_livro = pagina.locator("article").filter(
        has=pagina.locator("h3", has_text=padrao_titulo)
    ).first

    if card_livro.count() == 0:
        pagina.get_by_role(
            "button", name=re.compile(r"^\+\s*novo livro$", re.IGNORECASE)
        ).click()

        campo_livro_titulo = pagina.locator("#livro-titulo")
        botao_salvar_livro = pagina.get_by_role(
            "button", name=re.compile(r"^salvar rascunho$", re.IGNORECASE)
        )

        campo_livro_titulo.wait_for(state="visible")
        campo_livro_titulo.click()
        campo_livro_titulo.press_sequentially(
            obra.titulo, delay=VELOCIDADE_DIGITACAO_POEMA_MS, timeout=0
        )

        botao_salvar_livro.scroll_into_view_if_needed()
        botao_salvar_livro.click()

        campo_livro_titulo.wait_for(state="hidden", timeout=15000)

    # Aguarda o card do livro aparecer na lista e abre '+ Capítulo'
    card_livro.wait_for(state="visible", timeout=15000)
    card_livro.scroll_into_view_if_needed()
    card_livro.get_by_role(
        "button", name=re.compile(r"^\+\s*cap[íi]tulo$", re.IGNORECASE)
    ).click()

    campo_cap_titulo = pagina.locator("#cap-titulo")
    campo_cap_conteudo = pagina.locator("#cap-conteudo")
    botao_salvar_cap = pagina.get_by_role(
        "button", name=re.compile(r"^salvar rascunho$", re.IGNORECASE)
    )

    campo_cap_titulo.wait_for(state="visible")
    campo_cap_titulo.click()
    campo_cap_titulo.press_sequentially(
        obra.titulo, delay=VELOCIDADE_DIGITACAO_POEMA_MS, timeout=0
    )

    campo_cap_conteudo.scroll_into_view_if_needed()
    campo_cap_conteudo.click()
    campo_cap_conteudo.press_sequentially(
        obra.texto, delay=VELOCIDADE_DIGITACAO_LIVRO_MS, timeout=0
    )

    botao_salvar_cap.scroll_into_view_if_needed()
    botao_salvar_cap.click()

    campo_cap_titulo.wait_for(state="hidden", timeout=20000)


def tentar_fechar_modal(pagina: Page) -> None:
    """Tenta fechar o modal aberto caso algum erro aconteça antes do próximo item."""
    botao_fechar = pagina.get_by_role(
        "button", name=re.compile(r"^fechar$", re.IGNORECASE)
    ).first
    if botao_fechar.is_visible():
        pagina.once("dialog", lambda dialog: dialog.accept())
        botao_fechar.click()


def escolher_o_que_cadastrar() -> tuple[bool, bool]:
    print("\nO que você quer cadastrar agora?")
    print("  1 - Só Poemas")
    print("  2 - Só Livros")
    print("  3 - Poemas e Livros (padrão)")
    escolha = input("Digite 1, 2 ou 3 e aperte ENTER: ").strip()

    if escolha == "1":
        return True, False
    if escolha == "2":
        return False, True
    return True, True


def executar_robo() -> None:
    incluir_poemas, incluir_livros = escolher_o_que_cadastrar()

    obras: list[TextoObra] = []
    if incluir_poemas:
        obras.extend(carregar_poemas(PASTA_POEMAS))
    if incluir_livros:
        obras.extend(carregar_livros(PASTA_LIVROS))

    if not obras:
        print(
            "\n[Aviso] Nenhum arquivo .txt encontrado.\n"
            "Dica: rode primeiro 'python converter_para_txt.py' para gerar os .txt."
        )
        return

    historico = carregar_historico()
    pendentes = [o for o in obras if chave_obra(o) not in historico]
    ja_enviados = len(obras) - len(pendentes)

    print(f"\n[Info] Total de arquivos .txt encontrados: {len(obras)}")
    if ja_enviados:
        print(f"[Info] {ja_enviados} arquivo(s) já constam no histórico de envios.")
        resposta = input(
            "Deseja pular os que já foram enviados antes? [S/n] (digite N para cadastrar todos de novo): "
        ).strip().lower()
        if resposta in ("n", "nao", "não"):
            pendentes = list(obras)
            print("[Info] Ok! Todos os arquivos serão cadastrados novamente.")

    if not pendentes:
        print("[Info] Nenhum arquivo pendente para cadastrar.")
        return

    print(f"[Info] Fila para cadastrar agora: {len(pendentes)} item(ns):")
    for idx, obra in enumerate(pendentes, start=1):
        print(f"  {idx}. [{obra.tipo.upper()}] {obra.titulo}")

    with sync_playwright() as p:
        print("\n[Info] Abrindo o navegador Chromium maximizado...")
        navegador = p.chromium.launch(
            headless=False,
            slow_mo=ATRASO_ENTRE_ACOES_MS,
            args=["--start-maximized"],
        )

        try:
            contexto = navegador.new_context(no_viewport=True)
            pagina = contexto.new_page()

            print(f"[Info] Acessando {URL_ATELIE}...")
            try:
                pagina.goto(URL_ATELIE, wait_until="domcontentloaded")
            except PlaywrightError as erro:
                print(
                    f"[Erro] Não foi possível acessar {URL_ATELIE}. "
                    "Verifique se o servidor do Frente e Verso está rodando."
                )
                print(f"Detalhes técnicos: {erro}")
                return

            input(
                "\n>>> Faça seu login no navegador.\n"
                ">>> Quando já estiver no Ateliê, pressione ENTER aqui no terminal... "
            )

            salvos: list[str] = []
            falhas: list[tuple[str, str]] = []
            total = len(pendentes)

            for indice, obra in enumerate(pendentes, start=1):
                rotulo = f"[{obra.tipo.upper()}] {obra.titulo}"
                print(f"\n[{indice}/{total}] Cadastrando {rotulo}...")
                try:
                    if obra.tipo == "poema":
                        cadastrar_poema(pagina, obra)
                    else:
                        cadastrar_livro(pagina, obra)

                    historico.add(chave_obra(obra))
                    salvar_historico(historico)
                    salvos.append(rotulo)
                    print(f"[OK] {rotulo} salvo como rascunho!")
                except PlaywrightError as erro:
                    falhas.append((rotulo, str(erro)))
                    print(f"[Erro] Falha ao cadastrar {rotulo}: {erro}")
                    tentar_fechar_modal(pagina)

            print("\n========== RESUMO FINAL ==========")
            print(f"Fila processada: {total}")
            print(f"Salvos com sucesso: {len(salvos)}")
            print(f"Com erro: {len(falhas)}")
            if falhas:
                print("\nItens que falharam:")
                for titulo, motivo in falhas:
                    print(f" - {titulo}: {motivo}")
            print("==================================")

            input(
                "\n>>> Confira os rascunhos no navegador.\n"
                ">>> Pressione ENTER para fechar o navegador... "
            )

        finally:
            print("[Info] Fechando o navegador...")
            navegador.close()


if __name__ == "__main__":
    executar_robo()
