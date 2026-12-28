import argparse
import re
from pathlib import Path

from docx import Document
from pypdf import PdfReader

from leitor_poemas import PASTA_LIVROS, PASTA_POEMAS

EXTENSOES_SUPORTADAS = {".docx", ".pdf"}


def extrair_texto_docx(caminho: Path) -> str:
    """Extrai o texto de um arquivo .docx preservando quebras de parágrafo e pontuação."""
    documento = Document(caminho)
    linhas = [paragrafo.text.rstrip() for paragrafo in documento.paragraphs]
    texto = "\n".join(linhas)
    # Evita excesso de mais de 3 quebras seguidas, mantendo estrofes intactas
    texto = re.sub(r"\n{4,}", "\n\n\n", texto)
    return texto.strip()


def extrair_texto_pdf(caminho: Path) -> str:
    """Extrai o texto de um arquivo .pdf preservando quebras de linha e pontuação."""
    leitor = PdfReader(caminho)
    paginas: list[str] = []

    for pagina in leitor.pages:
        conteudo = pagina.extract_text() or ""
        conteudo = conteudo.replace("\r\n", "\n").replace("\r", "\n")
        linhas_limpas = [linha.rstrip() for linha in conteudo.split("\n")]
        texto_pagina = "\n".join(linhas_limpas).strip()
        if texto_pagina:
            paginas.append(texto_pagina)

    return "\n\n".join(paginas).strip()


def converter_arquivo(caminho: Path, sobrescrever: bool = False) -> str:
    """Converte um .docx ou .pdf para .txt ao lado do original (sem apagar o original)."""
    destino = caminho.with_suffix(".txt")

    if destino.exists() and not sobrescrever:
        return "pulado"

    extensao = caminho.suffix.lower()
    if extensao == ".docx":
        texto = extrair_texto_docx(caminho)
    elif extensao == ".pdf":
        texto = extrair_texto_pdf(caminho)
    else:
        return "ignorado"

    if not texto:
        print(f"  [Aviso] Nenhum texto extraído de '{caminho.name}'.")
        return "vazio"

    destino.write_text(texto + "\n", encoding="utf-8")
    return "convertido"


def converter_pasta(pasta: Path, sobrescrever: bool = False) -> None:
    if not pasta.exists():
        print(f"[Aviso] Pasta não encontrada: {pasta}")
        return

    print(f"\nProcessando pasta: {pasta}")
    arquivos = sorted(pasta.iterdir(), key=lambda p: p.name.lower())

    convertidos = 0
    pulados = 0
    erros = 0

    for arquivo in arquivos:
        if not arquivo.is_file():
            continue
        if arquivo.name.startswith("~$"):
            continue
        if arquivo.suffix.lower() not in EXTENSOES_SUPORTADAS:
            continue

        try:
            resultado = converter_arquivo(arquivo, sobrescrever=sobrescrever)
            if resultado == "convertido":
                convertidos += 1
                print(f"  [OK] {arquivo.name}  ->  {arquivo.with_suffix('.txt').name}")
            elif resultado == "pulado":
                pulados += 1
                print(f"  [Pulado] {arquivo.with_suffix('.txt').name} já existe")
        except Exception as erro:
            erros += 1
            print(f"  [Erro] Falha ao converter '{arquivo.name}': {erro}")

    print(f"Resumo ({pasta.name}): {convertidos} convertido(s), {pulados} pulado(s), {erros} erro(s).")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Converte arquivos .docx e .pdf das pastas Poemas e Livros para .txt."
    )
    parser.add_argument(
        "--sobrescrever",
        action="store_true",
        help="Sobrescreve arquivos .txt que já existam.",
    )
    args = parser.parse_args()

    print("=== CONVERSOR PARA .TXT (originais são mantidos intactos) ===")
    converter_pasta(PASTA_POEMAS, sobrescrever=args.sobrescrever)
    converter_pasta(PASTA_LIVROS, sobrescrever=args.sobrescrever)
    print("\nConcluído! Você pode abrir e revisar os .txt antes de rodar o robô.")


if __name__ == "__main__":
    main()
