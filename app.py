# streamlit_app.py

import streamlit as st
from datetime import date, timedelta 
from todos import TodoList, TodoItem, UrgentTodo
from typing import Literal

# -----------------------------------------------------------
# 1. 初始化與狀態管理 (Streamlit Session State)
# -----------------------------------------------------------

if 'todo_manager' not in st.session_state:
    st.session_state.todo_manager = TodoList()
    st.session_state.todo_manager.load()

if 'editing_item_id' not in st.session_state:
    st.session_state.editing_item_id = None

todo_manager: TodoList = st.session_state.todo_manager


# -----------------------------------------------------------
# 2. 核心操作函式
# -----------------------------------------------------------

def add_new_item(item_type: Literal['normal', 'urgent'], title: str, description: str, due_date: date = None):
    if not title:
        st.error("標題不可為空！")
        return

    try:
        if item_type == 'normal':
            new_item = TodoItem(title=title, description=description)
        else:
            new_item = UrgentTodo(title=title, description=description, due_date=due_date)

        todo_manager.add_item(new_item)
        st.success(f"成功新增：{title}")
        st.session_state.show_add_form = False
        
    except Exception as e:
        st.error(f"新增失敗: {e}")

    st.rerun()


def mark_item_done_by_id(item_id: str):
    if todo_manager.mark_done_by_id(item_id):
        st.success("事項已標記完成！")
    else:
        st.error("操作失敗：未找到該事項。")
    st.rerun()


def mark_item_undone_by_id(item_id: str):
    st.session_state.todo_manager.mark_undone_by_id(item_id)
    st.rerun()


def remove_item_by_id(item_id: str):
    try:
        if todo_manager.remove_by_id(item_id):
            st.warning("事項已移除。")
        else:
            st.error("操作失敗：未找到該事項。")

    except IndexError:
        st.error("移除失敗：索引錯誤。")

    st.rerun()


# -----------------------------------------------------------
# 3. Streamlit UI 佈局設計
# -----------------------------------------------------------

st.set_page_config(page_title="Todo List", layout="wide")
st.title("待辦事項管理")


# -----------------------------------------------------------
# ✅ ★ Expander 樣式 CSS（放在頁面頂部，一次注入）
# -----------------------------------------------------------
st.markdown("""
<style>

/* ======================================================= */
/* 基礎顏色定義 (適用於暗黑主題) */
/* ======================================================= */

/* 使用 Streamlit 變量來確保與暗黑主題兼容，但強制顏色以確保可讀性 */
:root {
    /* 主要邊框和強調色 */
    --todo-main-border: #4A90E2; /* 藍色 */
    /* Expander 標題背景色 */
    --todo-header-bg: #1F3B5F; /* 深藍色 */
    /* Expander 內容區背景色 (確保不是白色，且與暗黑主題兼容) */
    --todo-details-bg: #2B2F38; /* 稍微淺一點的深灰色 */
    /* 文字顏色 */
    --todo-text-color: #F0F0F0; /* 淺色字體 */
}

/* EXPANDER 外框 */
div[data-testid="stExpander"] {
    border: 2px solid var(--todo-main-border) !important;
    border-radius: 10px !important;
    margin-bottom: 12px !important;
    overflow: hidden !important;
}

/* EXPANDER Header（summary） */
div[data-testid="stExpander"] > details > summary {
    background: var(--todo-header-bg) !important;
    padding: 12px !important;
    /* 這裡必須是 0 0 0 0，讓外部容器的圓角生效 */
    border-radius: 0 !important; 
    cursor: pointer !important;
    font-weight: 600 !important;
}

/* Hover 效果 */
div[data-testid="stExpander"] > details > summary:hover {
    background: #2D5B8F !important; /* 較淺的深藍色 */
}

/* EXPANDER 內容區 */
div[data-testid="stExpanderDetails"] {
    background: var(--todo-details-bg) !important;
    padding: 15px !important;
    border-radius: 0 0 6px 6px !important;
    color: var(--todo-text-color) !important;
}

/* 確保 Expander 內容區內的文字（包括 markdown 輸出）都是淺色 */
div[data-testid="stExpanderDetails"] p, 
div[data-testid="stExpanderDetails"] h2,
div[data-testid="stExpanderDetails"] div,
div[data-testid="stExpanderDetails"] label {
    color: var(--todo-text-color) !important;
}

/* 確保 Expander 標題區的文字也是淺色 */
div[data-testid="stExpander"] > details > summary p {
    color: var(--todo-text-color) !important;
}

/* 內容區按鈕調整 */
div[data-testid="stExpanderDetails"] button {
    margin-top: 10px !important;
    /* 確保按鈕文字在暗黑主題下可見 */
    color: white !important; 
}

</style>
""", unsafe_allow_html=True)
# -----------------------------------------------------------

# -----------------------------------------------------------
# 側邊欄：新增表單
# -----------------------------------------------------------

with st.sidebar:
    st.header("➕ 新增待辦事項")

    item_type = st.radio("選擇事項類型", ('一般事項', '緊急事項'), key='item_type')

    new_title = st.text_input("標題", key='new_title')
    new_description = st.text_area("描述 (選填)", key='new_description')

    new_due_date = None
    if item_type == '緊急事項':
        default_date = date.today() + timedelta(days=1)
        new_due_date = st.date_input("截止日期", value=default_date, key='new_due_date')

    if st.button("確認新增"):
        add_new_item(
            'urgent' if item_type == '緊急事項' else 'normal',
            new_title,
            new_description,
            new_due_date
        )


# -----------------------------------------------------------
# 主畫面：清單展示
# -----------------------------------------------------------

st.header("📋 待辦清單")

if not todo_manager.todos:
    st.info("清單為空！請從側邊欄新增事項。")
else:
    sorted_todos = sorted(todo_manager.todos, key=lambda x: x.priority)

    for i, item in enumerate(sorted_todos):
        is_editing = st.session_state.editing_item_id == item.id
        display_index = i + 1

        status_emoji = "✅" if item.is_done else "❌"
        priority_tag = f"優先級:{item.priority}"

        with st.expander(
            f"[{display_index}] {status_emoji} **{item.title}** ({priority_tag})",
            expanded=is_editing
        ):
            if is_editing:
                st.subheader(f"編輯事項: {item.title}")

                with st.form(key=f"edit_form_{item.id}"):
                    new_title = st.text_input("新標題", value=item.title)
                    new_description = st.text_area("新描述", value=item.description, key=f"edit_desc_{item.id}")

                    col_save, col_cancel = st.columns(2)

                    if col_save.form_submit_button("💾 儲存修改"):
                        st.session_state.todo_manager.update_item_content(item.id, new_title, new_description)
                        st.session_state.editing_item_id = None
                        st.success("✅ 內容已儲存！")
                        st.rerun()

                    if col_cancel.form_submit_button("取消", type="secondary"):
                        st.session_state.editing_item_id = None
                        st.rerun()

            else:
                st.markdown(f"**類型:** {'緊急事項 (UrgentTodo)' if item.priority == 1 else '一般事項 (TodoItem)'}")
                st.markdown(f"**創建日期:** {item.created_at.strftime('%Y-%m-%d %H:%M')}")
                st.markdown(f"**描述:** {item.description}")

                if isinstance(item, UrgentTodo):
                    st.markdown(f"**🚨 截止日期:** **`{item.due_date}`**")

                col1, col2, col3 = st.columns([5, 4, 10])

                if not item.is_done and col1.button("標記完成", key=f"done_{item.id}"):
                    mark_item_done_by_id(item.id)

                elif item.is_done and col1.button("🔄 標記未完成", key=f"undone_btn_{item.id}"):
                    mark_item_undone_by_id(item.id)

                if col3.button("移除", key=f"remove_{item.id}"):
                    remove_item_by_id(item.id)

                if col2.button("編輯", key=f"edit_btn_{item.id}"):
                    st.session_state.editing_item_id = item.id
                    st.rerun()


if st.button("手動儲存並重新載入"):
    todo_manager.save()
    st.rerun()
