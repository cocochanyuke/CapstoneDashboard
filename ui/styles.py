# All application QSS is defined here for isolated visual changes.

STYLES = """
QMainWindow, QWidget, QDialog {
    background-color: #EDF2F5;
    color: #273746;
    font-family: Arial;
    font-size: 15px;
}
QLabel { background-color: transparent; }
#sidebar {
    background-color: #E4EDF1;
    border-right: 1px solid #DCE9F2;
}
#brand {
    color: #3F86AC;
    font-size: 34px;
    font-weight: 800;
}
#navButton {
    background-color: transparent;
    color: #244763;
    border: 1px solid transparent;
    border-radius: 10px;
    text-align: left;
    padding: 17px;
    font-size: 16px;
    font-weight: 600;
}
#navButton:hover { background-color: #D0E3EC; }
#navButton:pressed { background-color: #C0DBE8; }
#pageTitle {
    color: #244763;
    font-size: 30px;
    font-weight: 800;
    margin-bottom: 3px;
}
#statCard, #sensorCard, #historyCard {
    background-color: #F8FAF8;
    border: 1px solid #CFDDE3;
    border-radius: 14px;
    padding: 8px;
}
#statValue {
    color: #568FB1;
    font-size: 34px;
    font-weight: 800;
}
QPushButton {
    background-color: #5B9CC2;
    color: #FFFFFF;
    border: none;
    border-radius: 9px;
    padding: 12px 17px;
    font-size: 14px;
    font-weight: 700;
}
QPushButton:hover { background-color: #4E8CAD; }
#expandButton {
    background-color: #244763;
    color: #FFFFFF;
    border: 2px solid #244763;
    padding: 7px 11px;
    font-size: 13px;
    font-weight: 800;
}
#expandButton:hover { background-color: #35658A; border-color: #35658A; }

QPushButton:disabled { background-color: #E3EBF1; color: #8D9DAA; }
QComboBox {
    color: #173B5D;
    background-color: #F8FAF8;
    border: 1px solid #CDE4F4;
    border-radius: 9px;
    padding: 11px;
    font-size: 15px;
}
QScrollArea, QScrollArea > QWidget > QWidget { background-color: #EDF2F5; }
QTableWidget { background-color: #F8FAF8; alternate-background-color: #EEF4F5; color:#273746; border: 1px solid #CFDDE3; border-radius:8px; gridline-color:#DFE8E9; }
QHeaderView::section { background-color: #DFEAEE; color:#244763; padding:8px; border:none; }
QTableWidget::item:selected { background-color:#CEE3ED; color:#244763; }
QScrollBar:vertical { background:#E7EFF1; width:10px; }
QScrollBar::handle:vertical { background:#B6CDD6; border-radius:5px; }
#comparisonTray {
    background-color: #E7F0F3;
    border: 2px dashed #DBB568;
    border-radius: 12px;
    min-height: 56px;
}
"""

STYLES += """
#axisNote { color:#526D7D; font-size:12px; padding:0px; }
#chartStats { color:#244763; background-color:#E9F0F2; padding:6px 9px; border-radius:6px; font-weight:700; }
#pointInfo { color:#4A6A7D; font-size:12px; padding:2px 7px; }
#secondaryButton { background-color:#D8E9F0; color:#24506E; padding:7px 9px; border:1px solid #BCD7E6; }
#secondaryButton:hover { background-color:#C0DFEA; }
"""

STYLES += """
#timelineBar {
    background-color: #E7EFF2;
    border: 1px solid #CBDDE6;
    border-radius: 10px;
}
#timelineHeading { color:#35576E; font-size:12px; font-weight:700; }
#timelineReadout { color:#244763; font-size:13px; font-weight:700; }
#timelineSlider::groove:horizontal {
    background: #CCDDE4;
    height: 7px;
    border-radius: 3px;
}
#timelineSlider::handle:horizontal {
    background: #4E8CAD;
    border: 1px solid #356C8F;
    border-radius: 8px;
    width: 16px;
    margin: -6px 0;
}
#timelineSlider::handle:horizontal:hover { background:#DBB568; border-color:#B48A32; }
"""
