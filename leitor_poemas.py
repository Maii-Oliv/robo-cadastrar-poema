import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal


def carregar_env(caminho_env: Path | None = None) -> None:
    """Carrega variáveis de um arquivo .env local sem sobrescrever variáveis já definidas."""
    arquivo = caminho_env or (Path(__file__).resolve().parent / ".env")
    if not arquivo.exists():
        return

    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        chave = chave.strip()
        valor = valor.strip().strip('"').strip("'")
        os.environ.setdefault(chave, valor)


carregar_env()

_pasta_configurada = os.environ.get("PASTA_ESCRITOS", "").strip()
PASTA_ESCRITOS = (
    Path(_pasta_configurada)
    if _pasta_configurada
    else Path(__file__).resolve().parent / "dados" / "escritos"
)
PASTA_POEMAS = PASTA_ESCRITOS / "Poemas"
PASTA_LIVROS = PASTA_ESCRITOS / "Livros"
URL_ATELIE = os.environ.get("URL_ATELIE", "http://localhost:3000/atelie").strip()

TipoObra = Literal["poema", "livro"]


@dataclass
class TextoObra:
    """Representa um poema ou livro lido de um arquivo .txt."""

    titulo: str
    texto: str
    tipo: TipoObra
    caminho: Path


# Alias mantido por compatibilidade com versões anteriores
Poema = TextoObra


def ler_arquivo_txt(caminho: Path) -> str:
    """Lê um arquivo .txt tentando UTF-8 (com/sem BOM) e fallback para Windows-1252."""
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            conteudo = caminho.read_text(encoding=encoding)
            return conteudo.replace("\r\n", "\n").replace("\r", "\n").strip()
        except UnicodeDecodeError:
            continue

    raise ValueError(f"Não foi possível decodificar o arquivo: {caminho}")


def carregar_pasta(pasta: str | Path, tipo: TipoObra) -> list[TextoObra]:
    """Lê todos os arquivos .txt de uma pasta. Nome do arquivo = título; conteúdo = texto."""
    diretorio = Path(pasta)

    if not diretorio.exists():
        raise FileNotFoundError(f"Pasta não encontrada: {diretorio}")

    obras: list[TextoObra] = []

    for arquivo in sorted(diretorio.glob("*.txt"), key=lambda p: p.name.lower()):
        titulo = arquivo.stem.strip()
        texto = ler_arquivo_txt(arquivo)

        if not titulo or not texto:
            print(f"[Aviso] Arquivo ignorado por estar vazio: {arquivo.name}")
            continue

        obras.append(
            TextoObra(
                titulo=titulo,
                texto=texto,
                tipo=tipo,
                caminho=arquivo,
            )
        )

    return obras


def carregar_poemas(pasta: str | Path = PASTA_POEMAS) -> list[TextoObra]:
    """Carrega todos os poemas (.txt) da pasta de poemas."""
    return carregar_pasta(pasta, tipo="poema")


def carregar_livros(pasta: str | Path = PASTA_LIVROS) -> list[TextoObra]:
    """Carrega todos os livros (.txt) da pasta de livros."""
    return carregar_pasta(pasta, tipo="livro")


if __name__ == "__main__":
    print(f"Pasta base: {PASTA_ESCRITOS}\n")

    poemas = carregar_poemas()
    print(f"=== POEMAS (.txt): {len(poemas)} encontrado(s) ===")
    for indice, obra in enumerate(poemas, start=1):
        linhas = obra.texto.count("\n") + 1
        print(f"  {indice}. {obra.titulo} ({len(obra.texto)} caracteres, {linhas} linhas)")

    print()

    livros = carregar_livros()
    print(f"=== LIVROS (.txt): {len(livros)} encontrado(s) ===")
    for indice, obra in enumerate(livros, start=1):
        linhas = obra.texto.count("\n") + 1
        print(f"  {indice}. {obra.titulo} ({len(obra.texto)} caracteres, {linhas} linhas)")
