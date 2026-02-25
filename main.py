from kivy.app import App
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.core.window import Window
from kivy.utils import get_color_from_hex
from android import mActivity
from android.accessibilityservice import AccessibilityService
from android.permissions import request_permissions, Permission
from android.view import WindowManager
import re
import time

# 全局配置（可在APP内设置，先默认你的常用值）
CONFIG = {
    'speed': 300,          # 车速（米/分钟）
    'redundant_time': 5,   # 取餐/找地址冗余时间（分钟）
    'high_wage': 20,       # 高时薪阈值（元/小时）
    'mid_wage': 10,        # 中时薪阈值（元/小时）
    'high_margin': 2.0,    # 高时间裕度倍数
    'mid_margin': 1.2      # 中时间裕度倍数
}

# 全局存储：避免重复标注同一订单
LAST_ORDER_IDS = set()
FLOAT_LABELS = []

# 辅助功能：核心抓取+计算+标注
class RiderAccessibilityService(AccessibilityService):
    def __init__(self, app, **kwargs):
        super().__init__(** kwargs)
        self.app = app  # 关联Kivy主应用，用于更新悬浮窗

    def onAccessibilityEvent(self, event):
        # 仅监听京东秒送APP（包名需确认，若不对可自行替换）
        target_packages = ['com.jd.jdsongsong', 'com.jd.im.songsong']
        if event.packageName not in target_packages:
            return

        # 获取当前界面根节点
        root = self.getRootInActiveWindow()
        if not root:
            return

        # 清理过期标签
        self.clear_expired_labels()

        # 遍历所有订单节点（匹配京东秒送订单卡片特征）
        order_cards = self.find_order_cards(root)
        for card in order_cards:
            # 提取订单唯一标识（避免重复标注）
            order_id = self.extract_order_id(card)
            if not order_id or order_id in LAST_ORDER_IDS:
                continue
            LAST_ORDER_IDS.add(order_id)
            if len(LAST_ORDER_IDS) > 20:  # 限制缓存数量，避免卡顿
                LAST_ORDER_IDS.pop()

            # 提取订单核心数据
            order_data = self.extract_order_data(card)
            if not all(order_data.values()):
                continue  # 数据不全，跳过

            # 二维矩阵计算标签
            label_text, label_color = self.calculate_label(order_data)

            # 获取订单卡片在屏幕的位置（精准定位到右上角）
            card_bounds = card.getBoundsInScreen()
            # 标注位置：订单右上角，和原生标签对齐（微调坐标适配截图）
            label_x = card_bounds.right - 120
            label_y = card_bounds.top - 60

            # 生成嵌入式样式标签
            self.app.add_order_label(label_text, label_color, label_x, label_y)

    def find_order_cards(self, root):
        """匹配京东秒送订单卡片（特征：包含“抢单”按钮+价格+时长）"""
        order_cards = []
        def traverse(node):
            if node.getChildCount() == 0:
                return
            # 检查是否包含订单核心特征文本
            node_text = node.getText() or ""
            if "抢单" in node_text or "¥" in node_text and "分钟内" in node_text:
                order_cards.append(node)
                return  # 找到订单卡片，停止递归子节点
            for i in range(node.getChildCount()):
                traverse(node.getChildAt(i))
        traverse(root)
        return order_cards

    def extract_order_id(self, card):
        """提取订单唯一标识（用价格+时长+距离拼接，避免重复）"""
        text = self.get_node_full_text(card)
        money = re.search(r'¥(\d+\.?\d*)', text)
        time_limit = re.search(r'(\d+)分钟内', text)
        distance = re.search(r'(\d+\.?\d*)k?m', text)
        if money and time_limit and distance:
            return f"{money.group(1)}_{time_limit.group(1)}_{distance.group(1)}"
        return None

    def extract_order_data(self, card):
        """解析订单核心数据（适配你的截图样式）"""
        text = self.get_node_full_text(card)
        data = {
            'money': None,
            'time_limit': None,
            'total_distance': None
        }

        # 1. 提取单价（如¥4.19）
        money_match = re.search(r'¥(\d+\.?\d*)', text)
        if money_match:
            data['money'] = float(money_match.group(1))

        # 2. 提取配送时长（如36分钟内）
        time_match = re.search(r'(\d+)分钟内', text)
        if time_match:
            data['time_limit'] = int(time_match.group(1))

        # 3. 提取距离（适配截图：1.5km+908m → 转成米）
        dist_km = re.search(r'(\d+\.?\d*)km', text)
        dist_m = re.search(r'(\d+)m', text)
        total_dist = 0
        if dist_km:
            total_dist += float(dist_km.group(1)) * 1000
        if dist_m:
            total_dist += int(dist_m.group(1))
        if total_dist > 0:
            data['total_distance'] = total_dist

        return data

    def get_node_full_text(self, node):
        """递归获取节点及其子节点的所有文本"""
        text = node.getText() or ""
        for i in range(node.getChildCount()):
            text += " " + self.get_node_full_text(node.getChildAt(i))
        return text

    def calculate_label(self, order_data):
        """二维矩阵计算标签+颜色（适配你的核心逻辑）"""
        money = order_data['money']
        time_limit = order_data['time_limit']
        total_distance = order_data['total_distance']

        # 核心计算
        expect_time = (total_distance / CONFIG['speed']) + CONFIG['redundant_time']
        time_margin_ratio = time_limit / expect_time
        hourly_wage = (money / time_limit) * 60

        # 标签+颜色（匹配原生样式：绿色=好单，黄色=一般，红色=差单）
        if time_margin_ratio >= CONFIG['high_margin']:
            if hourly_wage >= CONFIG['high_wage']:
                return "🚀顶级好单", get_color_from_hex('#4CAF50')  # 绿色
            elif hourly_wage >= CONFIG['mid_wage']:
                return "✅优质单", get_color_from_hex('#8BC34A')    # 浅绿
            else:
                return "⚠️鸡肋单", get_color_from_hex('#FFC107')    # 黄色
        elif time_margin_ratio >= CONFIG['mid_margin']:
            if hourly_wage >= CONFIG['high_wage']:
                return "🚀黄金单", get_color_from_hex('#4CAF50')
            elif hourly_wage >= CONFIG['mid_wage']:
                return "✅可接单", get_color_from_hex('#FF9800')     # 橙色
            else:
                return "❌慎接单", get_color_from_hex('#FF5722')     # 橙红
        else:
            return "❌垃圾单", get_color_from_hex('#F44336')          # 红色

    def clear_expired_labels(self):
        """清理已消失订单的标签"""
        global FLOAT_LABELS
        for label in FLOAT_LABELS:
            if label not in self.app.root.children:
                FLOAT_LABELS.remove(label)

# Kivy主应用：悬浮窗载体+权限申请
class RiderLabelApp(App):
    def build(self):
        # 配置悬浮窗（透明背景，始终在最上层，适配鸿蒙）
        Window.clearcolor = (0, 0, 0, 0)  # 完全透明
        Window.size = (mActivity.getWindowManager().getDefaultDisplay().getWidth(),
                       mActivity.getWindowManager().getDefaultDisplay().getHeight())
        Window.window_manager = WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY

        # 请求核心权限（悬浮窗+辅助功能）
        request_permissions([
            Permission.SYSTEM_ALERT_WINDOW,
            Permission.BIND_ACCESSIBILITY_SERVICE
        ])

        self.layout = FloatLayout()
        # 添加设置按钮（后续可扩展自定义参数）
        self.settings_btn = Label(
            text='⚙️ 设置',
            font_size=20,
            color=get_color_from_hex('#FFFFFF'),
            background_color=get_color_from_hex('#00000080'),
            size_hint=(None, None),
            size=(100, 40),
            pos=(20, Window.height - 60)
        )
        self.layout.add_widget(self.settings_btn)

        # 初始化辅助功能服务
        self.accessibility_service = RiderAccessibilityService(self)
        return self.layout

    def add_order_label(self, text, color, x, y):
        """添加精准嵌入式标签"""
        global FLOAT_LABELS
        # 原生样式标签：圆角、背景半透明、白色字体
        label = Label(
            text=text,
            font_size=14,
            bold=True,
            color=get_color_from_hex('#FFFFFF'),
            background_color=(*color, 0.9),  # 背景色+透明度
            canvas.before=self.draw_rounded_rect(),
            size_hint=(None, None),
            size=(100, 30),
            pos=(x, y)
        )
        self.layout.add_widget(label)
        FLOAT_LABELS.append(label)

    def draw_rounded_rect(self):
        """绘制圆角矩形（匹配原生标签样式）"""
        from kivy.graphics import Color, RoundedRectangle
        canvas = FloatLayout().canvas
        with canvas:
            Color(1, 1, 1, 0)  # 透明画笔，仅用于占位
            RoundedRectangle(pos=(0, 0), size=(100, 30), radius=[8])
        return canvas

if __name__ == '__main__':
    RiderLabelApp().run()