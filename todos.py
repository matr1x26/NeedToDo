from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict
import json
import os
from decorators import auto_save



class TodoItem(BaseModel):
    """
    待辦事項的基本藍圖，使用 Pydantic 實現數據模型。
    - 練習繼承 BaseModel
    - 利用 Pydantic 的 Field 實現默認值和描述
    """

    # ------------------------------------
    # Pydantic V2 配置 (取代 class Config)
    # ------------------------------------

    model_config = ConfigDict(
        # 替代 V1 的 orm_mode=True。如果將來從資料庫或非 Model 類別創建物件，會很有用。
        from_attributes=True,  
        # 替代 V1 的 anystr_strip_whitespace=True。自動去除字串前後空白。
        str_strip_whitespace=True, 
        # 讓輸出的字典/JSON 中包含 property 方法 (如果我們有定義的話)
        # 例如，如果您定義了 @property def display_title()，這會讓它被包含。
        # 這裡我們可以先留著，以防未來增加 property。
        use_attributes=True 
    )


    # ------------------------------------
    # 1. 定義事項屬性
    # ------------------------------------

    title: str = Field(..., description = "事項標題(必須填寫)")
    description: str = Field(None, description = "事項描述(必須填寫)")
    created_at: datetime = Field(default_factory = datetime.now, description="創建時間(自動生成)")
    is_done: bool = Field(False, description = "是否完成(默認為未完成)")
    priority: int = Field(5, description="優先級 (1-5)，1 為最高優先級，預設為5")
    id: str = Field(
        default_factory=lambda: datetime.now().strftime('%Y%m%d%H%M%S'),
        description="事項的唯一識別碼 (自動生成)"
    )

    # ------------------------------------
    # 2. 核心行為 (方法)
    # ------------------------------------
    def mark_done(self) -> None:
        """標記事項為完成。"""
        self.is_done = True

        
    def get_display_color(self) -> str:
        """根據狀態或屬性決定顯示顏色 (簡化實作)。"""
        return "\033[92m" if self.is_done else "\033[93m" # 綠色/黃色

    def __str__(self) -> str:
        """自訂物件的字串表示 (多型基礎)。"""
        status = "✅" if self.is_done else "❌"
        color = self.get_display_color()
        reset = "\033[0m"
        
        # 顯示格式：[狀態] (P優先級) 標題 - 創建日期
        return (
            f"{color}"  # 應用顏色
            f"[{status}] (P{self.priority}) {self.title}"
            f" - 創建於: {self.created_at.strftime('%Y-%m-%d')}"
            f"{reset}" # 重設顏色
        )
    

class UrgentTodo(TodoItem):
    """
    緊急待辦事項模型 (子類別) - 繼承自 TodoItem。
    自動設定高優先權 (1)，並新增截止日期屬性。
    """

    priority: int = Field(1, description="優先級 (1-5)，1 為最高優先級")
    due_date: datetime = Field(..., description="截止日期 (必須填寫)")

    # ------------------------------------------------
    # 覆寫方法 (Overriding Method)
    # ------------------------------------------------

    def get_display_color(self) -> str:
        """覆寫顯示顏色方法，緊急事項顯示為紅色。"""
        #如果已完成，則用父類別原先設定的綠色，否則使用紅色
        return "\033[92m" if self.is_done else "\033[91m"
    
    def __str__(self) -> str:
        """覆寫父類別的字串表示，在結尾加入截止日期。"""
        parent_str = super().__str__().strip()
        output = parent_str[:-4] #
        
        return (
            f"{output}" 
            f" [截止日: {self.due_date}]"
            f"\033[0m" # 最後加上顏色重設
        )


DEFAULT_DATA_FILE = "data/todos.json"
class TodoList:
    """
    負責管理所有待辦事項 (TodoItem) 和資料持久化 (Persistence)。
    """

    def __init__(self, data_file: str = DEFAULT_DATA_FILE) -> None:
        """初始化 TodoList，並從指定的 JSON 檔案載入資料"""
        self.data_file = data_file
        self.todos: list[TodoItem] = []
        self.load()

    # ------------------------------------
    # 1. 持久化 (Persistence) 邏輯
    # ------------------------------------

    def save(self) -> None:
        """
        將清單中的所有 TodoItem 物件序列化 (Serialization) 成 JSON 格式並儲存。
        """
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)

        # 使用 Pydantic 的 model_dump_json 進行序列化
        # 由於清單可能包含不同子類別 (如 UrgentTodo)，迭代清單
        
        # 註：這裡假設我們未來會使用到多個類別，
        # Pydantic 讓 BaseModel 可以儲存子類別的資料

        todo_data = [todo.model_dump(mode='json') for todo in self.todos]
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(todo_data, f, ensure_ascii = False, indent = 4)

    
    def load(self) -> None:
        """
        從 JSON 檔案反序列化 (Deserialization) 資料並載入清單。
        """

        if not os.path.exists(self.data_file):
            print(">>> 尚未找到資料檔案，初始化空清單。")
            return
        
        try:
            with open(self.data_file, 'r', encoding = 'utf-8') as f:
                raw_data = json.load(f)
                self.todos = [TodoItem.model_validate(data) for data in raw_data]
                print(f">>> 成功載入 {len(self.todos)} 個待辦事項。")

        except (IOError, json.JSONDecodeError) as e:
            print(f">>> 載入資料時發生錯誤: {e}")
            self.todos = []


    # ------------------------------------
    # 2. 核心操作 (將應用 @auto_save 裝飾器)
    # ------------------------------------
    @auto_save
    def add_item(self, item: TodoItem) -> None:
        """
        新增一個 '已經被實例化' 的 TodoItem 或其子類別實例到清單中。
        
        Args:
            item: 必須是 TodoItem 或其子類別的實例。
        """
        if not isinstance(item, TodoItem):
            # 額外增加 Pydantic 模型檢查
            if not issubclass(type(item), BaseModel):
                raise TypeError("新增的物件必須是 TodoItem 或其子類別的實例。")
                
        self.todos.append(item)
        print(f"✅ 已新增事項: {item.title}")

    @auto_save
    def mark_done_by_id(self, item_id:str) -> None:
        """根據事項的 ID 標記為完成。"""
        for item in self.todos:
            if item.id == item_id:
                item.mark_done()
                print(f"🎉 事項 ID:{item_id} 已完成！")
                return True
        return False
    
    def mark_undone_by_id(self, item_id: str):
        """將指定 ID 的事項標記為未完成 (is_done=False)。"""
        for item in self.todos:
            if item.id == item_id and item.is_done:
                item.is_done = False
                self.save() # 狀態改變，必須儲存
                return True
        return False
    
    @auto_save
    def remove_by_id(self, item_id: str) -> bool:
        """根據事項的 ID 移除。"""
        initial_count = len(self.todos)
        # 過濾掉該 ID 的事項
        self.todos = [item for item in self.todos if item.id != item_id]
        
        if len(self.todos) < initial_count:
            print(f"🗑️ 事項 ID:{item_id} 已移除。")
            return True
        return False
    

    @auto_save # 編輯後自動儲存
    def update_item_content(self, item_id: str, new_title: str, new_description: str):
        """更新指定 ID 事項的標題和描述。"""
        # 遍歷正確的屬性 self.todos
        for item in self.todos: 
            if item.id == item_id:
                item.title = new_title
                item.description = new_description
                return True
        return False

    # ------------------------------------
    # 3. 顯示方法
    # ------------------------------------

    def display_list(self) -> None:
        """顯示所有待辦事項的清單。"""
        if not self.todos:
            print(">>> 待辦清單目前是空的。")
            return
        
        print("\n=== 待辦清單 (共 {}) ===".format(len(self.todos)))
        for idx, todo in enumerate(self.todos):
            print(f"{idx}. {todo}")
        print("=========================\n")
