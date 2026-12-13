STYLE = """
QWidget { background:#0a0a0a; color:#f2eded; font-size:13px; }
QLabel { background:transparent; }
QFrame#Card, QFrame#Panel { background:#141011; border:1px solid #33191b; border-radius:12px; }
QFrame#Card { border-top:3px solid #e02128; }
QFrame#Card[alarm="true"] { background:#c4161d; border-color:#ff5a60; }
QFrame#Card QLabel, QFrame#Panel QLabel { border:none; }
QLabel#Title { font-size:20px; font-weight:800; letter-spacing:1px; }
QLabel#Caption { color:#b59a9c; font-size:11px; font-weight:700; }
QLabel#Value { font-size:30px; font-weight:800; }
QPushButton, QComboBox, QDoubleSpinBox, QLineEdit { background:#1c1617; border:1px solid #4a2427;
  border-radius:7px; padding:7px 12px; }
QPushButton:hover { border-color:#e02128; background:#2a1517; }
QPushButton#Primary, QPushButton:checked { background:#e02128; border-color:#ff5a60; color:#ffffff;
  font-weight:700; }
QComboBox:focus, QDoubleSpinBox:focus, QLineEdit:focus { border-color:#e02128; }
QComboBox QAbstractItemView { selection-background-color:#e02128; }
QTabWidget::pane { border:1px solid #33191b; border-radius:8px; }
QTabBar::tab { background:transparent; color:#b59a9c; padding:9px 18px; border-bottom:2px solid transparent; }
QTabBar::tab:selected { color:#ffffff; border-bottom:2px solid #e02128; }
QStatusBar { color:#b59a9c; border-top:1px solid #33191b; }
"""
