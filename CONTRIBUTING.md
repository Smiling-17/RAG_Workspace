# Contributing

Thank you for your interest in improving **RAG Workspace**.

This project combines a local RAG core, a CLI workflow, and a Streamlit web application. To keep the repository clean and predictable, please follow the guidelines below when contributing.

## 1. Before you start

- Read the root [README.md](README.md) first
- Make sure your environment can run both the CLI and the web app
- Make sure Ollama is available locally if your changes touch the RAG runtime

## 2. Recommended local checks

Before opening a pull request, it is helpful to verify:

```bash
python -m compileall web_app
streamlit run web_app/app.py
python main.py
```

If your change only affects documentation or repository metadata, you do not need to run the full runtime flow.

## 3. Repository hygiene

Please do **not** commit local runtime artifacts by default:

- PDF files inside `documents/`
- generated FAISS files inside `faiss_index/`
- session JSON files inside `memory/`
- runtime metadata inside `web_app/data/`

The repository is intentionally configured so the source code and documentation are tracked, while local data stays local.

## 4. Scope awareness

When making UI changes in the Streamlit app:

- keep new UI-specific code inside `web_app/` whenever possible
- avoid unnecessary edits to the core RAG logic unless the task truly requires it

When changing the core retrieval flow:

- verify that both the CLI and the web app still behave consistently

## 5. Documentation quality

If you change important behavior, please update the documentation too:

- root `README.md`
- any relevant inline comments or setup notes

## 6. Commit quality

Good contributions are:

- focused
- readable
- easy to review
- consistent with the existing structure

Small, well-scoped pull requests are strongly preferred over large mixed changes.

---

## Đóng góp

Cảm ơn bạn đã quan tâm tới việc cải thiện **RAG Workspace**.

Đây là project kết hợp giữa lõi RAG local, luồng CLI và ứng dụng Streamlit. Để repo luôn sạch và dễ bảo trì, vui lòng lưu ý:

- đọc `README.md` trước khi sửa
- hạn chế commit artifact runtime và dữ liệu local
- với thay đổi UI, ưu tiên giữ code mới trong `web_app/`
- nếu thay đổi logic lõi, hãy kiểm tra lại cả CLI lẫn web app
- nếu thay đổi hành vi quan trọng, hãy cập nhật lại tài liệu tương ứng
