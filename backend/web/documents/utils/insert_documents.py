"""知识库解析与入库模块。

支持：
1. raw/ 目录下内置全局文档（.txt / .md / .pdf），metadata 标为 character_id='global'
2. 网页端上传的 KnowledgeDocument（按角色隔离或管理员全局），支持热入库与热删除
3. .md 按标题 + 长度切分，.pdf 按页提取文本 + 长度切分，.txt 按长度切分
4. metadata 统一包含 source（文件名）、section（小节/页码）、character_id、doc_id
"""
import os
from pathlib import Path

import lancedb
from django.conf import settings
from langchain_community.vectorstores import LanceDB
from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)
from pypdf import PdfReader

from web.documents.utils.custom_embeddings import CustomEmbeddings
from web.documents.utils.retriever import clear_retrieval_caches

DOCS_SUBDIR = Path('web') / 'documents'
TABLE_NAME = 'my_knowledge_base'

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

MD_HEADERS = [
    ('#', 'h1'),
    ('##', 'section'),
    ('###', 'subsection'),
]


def _docs_dir() -> Path:
    """延迟求值：模块级直接读 settings.BASE_DIR 会在 Django 未 setup 时炸。"""
    return Path(settings.BASE_DIR) / DOCS_SUBDIR


def _read_text_file(path: Path) -> str:
    for encoding in ('utf-8', 'utf-8-sig', 'gb18030', 'gbk'):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding='utf-8', errors='ignore')


def _make_chunk(content: str, source: str, section: str = '', character_id: str = 'global', doc_id: str = ''):
    return Document(
        page_content=content,
        metadata={
            'source': source,
            'section': section.strip() or '（无小节）',
            'character_id': str(character_id or 'global'),
            'doc_id': str(doc_id or f'file:{source}'),
        },
    )


def parse_document_to_chunks(
    file_path: Path,
    source_name: str,
    character_id: str = 'global',
    doc_id: str = '',
) -> list[Document]:
    """将单个 .md / .txt / .pdf 文件解析并切分为带溯源与角色隔离 metadata 的片段。"""
    ext = file_path.suffix.lower()
    length_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )
    chunks: list[Document] = []

    if ext == '.pdf':
        reader = PdfReader(str(file_path))
        for page_no, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or '').strip()
            if not text:
                continue
            section = f'第 {page_no} 页'
            for sub in length_splitter.split_text(text):
                if sub.strip():
                    chunks.append(_make_chunk(sub.strip(), source_name, section, character_id, doc_id))
        if not chunks:
            raise ValueError('PDF 中未提取到可选中文本，暂不支持纯图片扫描版 PDF')
        return chunks

    if ext not in ('.md', '.markdown', '.txt'):
        raise ValueError(f'暂不支持的文件格式：{ext or "未知"}（仅支持 .md / .txt / .pdf）')

    text = _read_text_file(file_path).strip()
    if not text:
        raise ValueError('文档正文为空，无法入库')

    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=MD_HEADERS,
        strip_headers=False,
    )
    has_headers = ext in ('.md', '.markdown') or any(
        line.lstrip().startswith('#') for line in text.splitlines()
    )
    if has_headers:
        try:
            pieces = header_splitter.split_text(text)
        except Exception:
            pieces = []
        if pieces:
            for piece in pieces:
                section = (
                    piece.metadata.get('section')
                    or piece.metadata.get('h1')
                    or piece.metadata.get('subsection')
                    or ''
                )
                for sub in length_splitter.split_text(piece.page_content):
                    if sub.strip():
                        chunks.append(_make_chunk(sub.strip(), source_name, section, character_id, doc_id))
            if chunks:
                return chunks

    for sub in length_splitter.split_text(text):
        if sub.strip():
            chunks.append(_make_chunk(sub.strip(), source_name, '', character_id, doc_id))
    return chunks


def _load_builtin_chunks() -> tuple[int, list[Document]]:
    """加载 raw/ 目录（或回退 data.txt）下的内置全局文档并切分。"""
    docs_dir = _docs_dir()
    raw_dir = docs_dir / 'raw'
    paths: list[Path] = []
    if raw_dir.exists():
        paths = sorted(raw_dir.glob('*.txt')) + sorted(raw_dir.glob('*.md')) + sorted(raw_dir.glob('*.pdf'))
    if not paths:
        legacy = docs_dir / 'data.txt'
        if legacy.exists():
            paths = [legacy]

    chunks: list[Document] = []
    loaded_files = 0
    for path in paths:
        loaded_files += 1
        chunks.extend(
            parse_document_to_chunks(
                file_path=path,
                source_name=path.name,
                character_id='global',
                doc_id=f'builtin:{path.name}',
            )
        )
    return loaded_files, chunks


def _load_db_document_chunks() -> tuple[int, list[Document]]:
    """如 Django 数据库已初始化，一并加载网页端上传的 KnowledgeDocument。"""
    try:
        from web.models.knowledge import KnowledgeDocument
        docs = list(KnowledgeDocument.objects.select_related('character').all())
    except Exception:
        return 0, []

    chunks: list[Document] = []
    loaded = 0
    for doc in docs:
        try:
            file_path = Path(doc.file.path)
        except Exception:
            continue
        if not file_path.exists():
            continue
        char_scope = str(doc.character_id) if doc.character_id else 'global'
        try:
            doc_chunks = parse_document_to_chunks(
                file_path=file_path,
                source_name=doc.source_name,
                character_id=char_scope,
                doc_id=str(doc.id),
            )
        except Exception:
            continue
        loaded += 1
        chunks.extend(doc_chunks)
    return loaded, chunks


def _has_scoped_schema(table) -> bool:
    try:
        meta_field = table.schema.field('metadata')
        names = {child.name for child in getattr(meta_field, 'type', [])}
        return {'source', 'section', 'character_id', 'doc_id'}.issubset(names)
    except Exception:
        return False


def _sql_quote(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def upsert_document_chunks(
    file_path: Path,
    source_name: str,
    character_id: str = 'global',
    doc_id: str = '',
) -> int:
    """热更新单个文档到 LanceDB，并立即刷新检索缓存。"""
    chunks = parse_document_to_chunks(
        file_path=file_path,
        source_name=source_name,
        character_id=character_id,
        doc_id=doc_id,
    )
    storage_dir = _docs_dir() / 'lancedb_storage'
    storage_dir.mkdir(parents=True, exist_ok=True)
    db = lancedb.connect(str(storage_dir))
    embeddings = CustomEmbeddings()

    table_names = set(db.table_names()) if hasattr(db, 'table_names') else set()
    if TABLE_NAME not in table_names:
        insert_documents()
        if str(doc_id).startswith('builtin:'):
            return len(chunks)
        # insert_documents 已包含当前 DB 文档，直接返回最新计数
        return len(chunks)

    table = db.open_table(TABLE_NAME)
    if not _has_scoped_schema(table):
        insert_documents()
        return len(chunks)

    if doc_id:
        try:
            table.delete(f'metadata.doc_id = {_sql_quote(doc_id)}')
        except Exception:
            pass

    vector_db = LanceDB(
        connection=db,
        embedding=embeddings,
        table_name=TABLE_NAME,
    )
    vector_db.add_documents(chunks)
    clear_retrieval_caches()
    return len(chunks)


def delete_document_chunks(doc_id: str):
    """从 LanceDB 热删除指定 doc_id 的全部片段并刷新检索缓存。"""
    if not doc_id:
        return
    storage_dir = _docs_dir() / 'lancedb_storage'
    if not storage_dir.exists():
        return
    db = lancedb.connect(str(storage_dir))
    if TABLE_NAME not in (db.table_names() if hasattr(db, 'table_names') else []):
        return
    table = db.open_table(TABLE_NAME)
    if not _has_scoped_schema(table):
        return
    table.delete(f'metadata.doc_id = {_sql_quote(doc_id)}')
    clear_retrieval_caches()


def delete_character_chunks(character_id: int):
    """删除某角色对应的全部专属向量片段并刷新缓存。"""
    if not character_id:
        return
    storage_dir = _docs_dir() / 'lancedb_storage'
    if not storage_dir.exists():
        return
    db = lancedb.connect(str(storage_dir))
    if TABLE_NAME not in (db.table_names() if hasattr(db, 'table_names') else []):
        return
    table = db.open_table(TABLE_NAME)
    if not _has_scoped_schema(table):
        return
    table.delete(f'metadata.character_id = {_sql_quote(str(character_id))}')
    clear_retrieval_caches()


def insert_documents():
    """全量重建知识库（内置 raw/ 文档 + 数据库已上传文档）。"""
    builtin_files, builtin_chunks = _load_builtin_chunks()
    db_files, db_chunks = _load_db_document_chunks()
    chunks = builtin_chunks + db_chunks
    if not chunks:
        raise FileNotFoundError(f'没有找到任何可入库文档：{_docs_dir() / "raw"}')

    print(f'加载 {builtin_files + db_files} 个文件（内置 {builtin_files} + 上传 {db_files}），切分成 {len(chunks)} 个片段')

    embeddings = CustomEmbeddings()
    storage_dir = _docs_dir() / 'lancedb_storage'
    storage_dir.mkdir(parents=True, exist_ok=True)
    db = lancedb.connect(str(storage_dir))
    try:
        db.drop_table(TABLE_NAME)
    except Exception:
        pass
    vector_db = LanceDB.from_documents(
        documents=chunks,
        embedding=embeddings,
        connection=db,
        table_name=TABLE_NAME,
        mode='create',
    )
    clear_retrieval_caches()
    print(f'已写入 {vector_db._table.count_rows()} 行')
    for chunk in chunks[:3]:
        print('  样例:', chunk.metadata, '|', chunk.page_content[:40].replace('\n', ' '))


if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    import django

    django.setup()

    from dotenv import load_dotenv

    load_dotenv(Path(settings.BASE_DIR).parent / '.env')
    insert_documents()
