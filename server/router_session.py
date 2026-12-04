class RouterSession:
 def __init__(self,path=None):self.path=None
 def load(self):return None
 def save(self,*args):raise ValueError("native_vault_required")
 def clear(self):pass
