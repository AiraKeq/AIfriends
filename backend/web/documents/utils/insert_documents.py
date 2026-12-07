"""知识库入库脚本。

和旧版的区别：
1. 支持 raw/ 目录下多个 .txt/.md（旧版只会读死 data.txt）
2. 有 markdown 标题时先按标题切，再按长度切 —— 片段带「小节」metadata
3. metadata 统一成 source（文件名）+ section（小节），检索侧可追溯
4. 路径全部用绝对路径，不依赖 cwd
"""
import os
from pathlib import Path

import lancedb
from django.conf import settings
from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import LanceDB
from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

from web.documents.utils.custom_embeddings import CustomEmbeddings
from web.documents.utils.retriever import clear_retrieval_caches

DOCS_SUBDIR = Path('web') / 'documents'
TABLE_NAME = 'my_knowledge_base'

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

# markdown 标题切分：## 当小节，### 当子小节
MD_HEADERS = [
    ('#', 'h1'),
    ('##', 'section'),
    ('###', 'subsection'),
]


def _docs_dir() -> Path:
    """延迟求值：模块级直接读 settings.BASE_DIR 会在 Django 未 setup 时炸。"""
    return Path(settings.BASE_DIR) / DOCS_SUBDIR


def _load_documents():
    """加载原始文档：优先 raw/ 目录，找不到就兼容旧的 data.txt。"""
    docs_dir = _docs_dir()
    raw_dir = docs_dir / 'raw'
    paths = []
    if raw_dir.exists():
        paths = sorted(raw_dir.glob('*.txt')) + sorted(raw_dir.glob('*.md'))
    if not paths:
        legacy = docs_dir / 'data.txt'
        if legacy.exists():
            paths = [legacy]
    if not paths:
        raise FileNotFoundError(f'没有找到任何文档：{raw_dir} 或 {docs_dir / "data.txt"}')

    documents = []
    for path in paths:
        loader = TextLoader(str(path), encoding='utf-8')
        for doc in loader.load():
            # source 统一成文件名，不要把相对路径存进去
            doc.metadata['source'] = path.name
            documents.append(doc)
    return documents


def _make_chunk(content, source, section=''):
    return Document(
        page_content=content,
        metadata={
            'source': source,
            'section': section.strip() or '（无小节）',
        },
    )


def _split(documents):
    """先按 markdown 标题切，再按长度切；没有标题就只按长度切。"""
    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=MD_HEADERS,
        strip_headers=False,
    )
    length_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )

    chunks = []
    for doc in documents:
        text = doc.page_content
        source = doc.metadata.get('source', 'unknown')

        has_headers = any(line.lstrip().startswith('#') for line in text.splitlines())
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
                        or ''
                    )
                    for sub in length_splitter.split_text(piece.page_content):
                        chunks.append(_make_chunk(sub, source, section))
                continue

        for sub in length_splitter.split_text(text):
            chunks.append(_make_chunk(sub, source))
    return chunks


def insert_documents():
    """全量重建知识库（mode='overwrite'）。"""
    documents = _load_documents()
    chunks = _split(documents)
    print(f'加载 {len(documents)} 个文件，切分成 {len(chunks)} 个片段')

    embeddings = CustomEmbeddings()
    db = lancedb.connect(str(_docs_dir() / 'lancedb_storage'))
    # ★ 先删旧表再建 ★
    #   mode='overwrite' 会拿旧表 schema 对齐新数据，字段一多（比如新增 section）
    #   就报 "Field 'section' not found in target schema"。直接 drop 最干净。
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
