from functools import wraps
from typing import Callable, TypeVar, Any

T = TypeVar('T', bound=Callable[..., Any])
Method = Callable[..., Any]


def auto_save(func: Method) -> Method:

    """
    一個裝飾器，用於 TodoList 類別的方法。
    在被裝飾的方法執行後，會自動呼叫該實例的 save() 方法來儲存資料。
    
    Args:
        func: 被裝飾的方法 (例如 add_item, mark_done)。
        
    Returns:
        wrapper 函式。
    """

    @wraps(func)
    def wrapper(self: T, *args: Any, **kwargs: Any) -> Any:

        # 1. 執行原始方法
        result = func(self, *args, **kwargs)
        # 2. 檢查實例是否具有 save 方法，並呼叫它 (這是關鍵的自動儲存邏輯)
        # 確保只有當方法執行成功後才儲存
        if hasattr(self, 'save') and callable(self.save):
            print(">>> 狀態改變，觸發自動儲存...")
            self.save()  # 假設 TodoList 實例具有 save() 方法
            
        return result
        
    return wrapper  