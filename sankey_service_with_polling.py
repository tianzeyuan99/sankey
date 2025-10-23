#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
桑基图生成服务 - 带轮询功能
每2秒检查Excel文件变化，自动生成桑基图
"""

import os
import time
import pandas as pd
from pyecharts.charts import Sankey
from pyecharts import options as opts
import logging
from datetime import datetime
import hashlib
import threading
import signal
import sys
import requests
import urllib.parse

# 颜色调色板
COLOR_PALETTE = [
    "#5470c6", "#91cc75", "#fac858", "#ee6666", "#73c0de", "#3ba272",
    "#fc8452", "#9a60b4", "#ea7ccc", "#5d7092", "#6e9ef1", "#f6c555",
    "#ef6567", "#95d475", "#f7a35c", "#8085e9", "#f15c80", "#e4d354",
    "#2b908f", "#f45b5b"
]

class SankeyService:
    def __init__(self,
                 watch_dir="/Users/tianzeyuan/Desktop/桑基图测试/excel",
                 output_dir="/Users/tianzeyuan/Desktop/桑基图测试/sankey",
                 log_file="/Users/tianzeyuan/Desktop/桑基图测试/sankey_service.log",
                 poll_interval=2
                 ):
        
        self.watch_dir = watch_dir
        self.output_dir = output_dir
        self.poll_interval = poll_interval
        self.log_file = log_file  # 先赋值log_file
        self.running = False
        self.file_hashes = {}  # 记录文件哈希值，用于检测变化
        
        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        log_dir = os.path.dirname(log_file)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
        
        self.setup_logging()
        self.logger.info("桑基图服务初始化完成")
    
    def setup_logging(self):
        """设置日志"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def get_file_hash(self, file_path):
        """计算文件哈希值"""
        try:
            with open(file_path, 'rb') as f:
                return hashlib.md5(f.read()).hexdigest()
        except:
            return None
    
    def find_xlsx_files(self):
        """查找Excel文件"""
        xlsx_files = []
        if os.path.exists(self.watch_dir):
            for file in os.listdir(self.watch_dir):
                if file.lower().endswith('.xlsx'):
                    xlsx_files.append(os.path.join(self.watch_dir, file))
        return xlsx_files

    def _is_edges_file(self, path):
        """快速判断是否为边表文件(包含source/target/value列)"""
        try:
            df = pd.read_excel(path, nrows=1)
            cols = set([c.strip() for c in df.columns.astype(str)])
            return {'source', 'target'}.issubset(cols) and (
                'value' in cols or 'Value' in cols or 'VALUE' in cols)
        except Exception:
            return False

    def _is_budget_file(self, path):
        """粗略判断是否为预算文件(第一列像时间，后续成对列)"""
        try:
            df = pd.read_excel(path, nrows=1)
            return 'source' not in df.columns and 'target' not in df.columns
        except Exception:
            return False
    
    def convert_budget_to_edges(self, budget_file_path):
        """将预算文件转换为边表文件"""
        try:
            import pandas as pd
            import re
            
            self.logger.info("开始转换预算文件为边表: {}".format(os.path.basename(budget_file_path)))
            
            # 读取预算文件
            budget_df = pd.read_excel(budget_file_path)
            
            # 按照固定模式识别列
            time_col = budget_df.columns[0]  # 第1列：会议时间
            project_cols = [budget_df.columns[i] for i in range(1, len(budget_df.columns) - 1, 2)]  # 偶数位置：项目列
            description_cols = [budget_df.columns[i] for i in range(2, len(budget_df.columns) - 1, 2)]  # 奇数位置：描述列
            
            # 从实际数据中读取会议时间
            meetings = budget_df[time_col].dropna().tolist()
            
            # 动态生成版本别名
            version_aliases = {}
            for meeting in meetings:
                if "初始" in meeting:
                    version_aliases[meeting] = "初始"
                elif "第一次" in meeting:
                    version_aliases[meeting] = "第一次"
                elif "第二次" in meeting:
                    version_aliases[meeting] = "第二次"
                elif "第三次" in meeting:
                    version_aliases[meeting] = "第三次"
                elif "第四次" in meeting:
                    version_aliases[meeting] = "第四次"
                elif "最终" in meeting:
                    version_aliases[meeting] = "最终"
                else:
                    version_aliases[meeting] = "第{}次".format(meetings.index(meeting)+1)
            
            # 创建项目名称到描述列的映射
            project_to_description = {}
            for i, project_col in enumerate(project_cols):
                if i < len(description_cols):
                    project_to_description[project_col] = description_cols[i]
            
            # 中文数字映射
            chinese_numerals = ['一', '二', '三', '四', '五', '六', '七', '八', '九', '十']
            
            # 生成桑基图边表数据
            edges = []
            
            # 遍历每个项目
            for project_col in project_cols:
                project_name = project_col
                
                # 获取该项目在各会议的预算值
                project_values = {}
                for meeting in meetings:
                    value = budget_df[budget_df[time_col] == meeting][project_col].iloc[0]
                    project_values[meeting] = value if pd.notnull(value) else 0
                
                # 生成项目内部的版本间流动
                for i in range(len(meetings) - 1):
                    from_meeting = meetings[i]
                    to_meeting = meetings[i + 1]
                    
                    from_alias = version_aliases.get(from_meeting, from_meeting)
                    to_alias = version_aliases.get(to_meeting, to_meeting)
                    
                    from_value = project_values[from_meeting]
                    to_value = project_values[to_meeting]
                    
                    # 主要流动（取较小值）
                    main_flow = min(from_value, to_value)
                    if main_flow > 0:
                        source_node = "{}（{}）".format(project_name, from_alias)
                        target_node = "{}（{}）".format(project_name, to_alias)
                        
                        # 获取描述
                        description = ""
                        if project_name in project_to_description:
                            desc_col = project_to_description[project_name]
                            desc_value = budget_df[budget_df[time_col] == from_meeting][desc_col].iloc[0]
                            if pd.notnull(desc_value):
                                description = str(desc_value)
                        
                        edges.append({
                            "source": source_node,
                            "target": target_node,
                            "value": main_flow
                        })
                    
                    # 差异流动（通过资源池）
                    if from_value > to_value:
                        # 多余部分流入资源池
                        excess = from_value - to_value
                        if excess > 0:
                            resource_pool = "资源池{}".format(chinese_numerals[i] if i < len(chinese_numerals) else str(i+1))
                            source_node = "{}（{}）".format(project_name, from_alias)
                            edges.append({
                                "source": source_node,
                                "target": resource_pool,
                                "value": excess
                            })
                    elif to_value > from_value:
                        # 不足部分从资源池流出
                        deficit = to_value - from_value
                        if deficit > 0:
                            resource_pool = "资源池{}".format(chinese_numerals[i] if i < len(chinese_numerals) else str(i+1))
                            target_node = "{}（{}）".format(project_name, to_alias)
                            edges.append({
                                "source": resource_pool,
                                "target": target_node,
                                "value": deficit
                            })
            
            # 生成边表DataFrame
            edges_df = pd.DataFrame(edges)
            
            # 保存边表文件
            edges_file_path = os.path.join(self.watch_dir, "sankey_edges_converted.xlsx")
            edges_df.to_excel(edges_file_path, index=False)
            
            self.logger.info("成功转换预算文件为边表: {}, 边数: {}".format(os.path.basename(edges_file_path), len(edges_df)))
            return edges_file_path
            
        except Exception as e:
            self.logger.error("转换预算文件失败: {}".format(e))
            return None

    def process_directory_once(self):
        """处理目录：若存在预算文件则转换为边表，然后生成桑基图"""
        xlsx_files = self.find_xlsx_files()
        if not xlsx_files:
            return False

        edges_file = None
        budget_file = None

        # 先根据列结构识别
        for p in xlsx_files:
            if self._is_edges_file(p):
                edges_file = p
            elif self._is_budget_file(p):
                budget_file = p

        # 如果识别失败，按文件名兜底
        if edges_file is None:
            for p in xlsx_files:
                name = os.path.basename(p).lower()
                if 'edge' in name or ('source' in name and 'target' in name):
                    edges_file = p
                    break

        # 如果只有预算文件，先转换为边表
        if budget_file and not edges_file:
            self.logger.info("检测到预算文件，正在转换为边表...")
            edges_file = self.convert_budget_to_edges(budget_file)
            if not edges_file:
                self.logger.error("预算文件转换失败")
                return False

        if edges_file is None:
            self.logger.error("目录中未找到边表文件或预算文件")
            return False

        self.logger.info("检测到边表文件: {}".format(os.path.basename(edges_file)))
        if budget_file:
            self.logger.info("检测到预算文件: {}".format(os.path.basename(budget_file)))

        # 输出文件名基于预算文件或边表文件
        if budget_file:
            # 如果有预算文件，使用预算文件名
            base_name = os.path.splitext(os.path.basename(budget_file))[0]
            out_name = "{}_桑基图.html".format(base_name)
        else:
            # 如果没有预算文件，使用边表文件名
            base_name = os.path.splitext(os.path.basename(edges_file))[0]
            out_name = "sankey_{}.html".format(base_name)
        
        out_path = os.path.join(self.output_dir, out_name)

        ok = self.generate_sankey_chart(edges_file, out_path, budget_file)
        if ok:
            # 删除已处理Excel，避免重复
            files_to_delete = [edges_file, budget_file]
            # 如果边表是转换生成的，也要删除
            if edges_file and "converted" in edges_file:
                files_to_delete.append(edges_file)
            
            for p in files_to_delete:
                if p and os.path.exists(p):
                    try:
                        os.remove(p)
                        self.logger.info("已删除Excel文件: {}".format(os.path.basename(p)))
                    except Exception as e:
                        self.logger.warning("删除失败 {}: {}".format(os.path.basename(p), e))
        return ok
    
    def has_file_changed(self, file_path):
        """检查文件是否发生变化"""
        current_hash = self.get_file_hash(file_path)
        if current_hash is None:
            return False
        
        file_name = os.path.basename(file_path)
        if file_name not in self.file_hashes:
            self.file_hashes[file_name] = current_hash
            return True  # 新文件
        
        if self.file_hashes[file_name] != current_hash:
            self.file_hashes[file_name] = current_hash
            return True  # 文件已修改
        
        return False
    
    def extract_phases_from_nodes(self, nodes):
        """从节点名称中提取会议阶段"""
        phases = set()
        for node in nodes:
            if '（' in node and '）' in node:
                phase = node.split('（')[1].split('）')[0]
                phases.add(phase)
        return sorted(list(phases))
    
    def extract_projects_from_nodes(self, nodes):
        """从节点名称中提取项目名称"""
        projects = set()
        for node in nodes:
            if '（' in node and '）' in node:
                project = node.split('（')[0]
                projects.add(project)
        return sorted(list(projects))
    
    def load_project_descriptions(self, budget_file):
        """从预算文件中加载节点描述信息"""
        if not os.path.exists(budget_file):
            return {}
        
        try:
            budget_df = pd.read_excel(budget_file)
            time_col = budget_df.columns[0]
            data_cols = budget_df.columns[1:-1]
            
            # 识别项目列和描述列
            project_cols = []
            description_cols = []
            
            for i in range(0, len(data_cols), 2):
                if i < len(data_cols):
                    project_cols.append(data_cols[i])
                if i + 1 < len(data_cols):
                    description_cols.append(data_cols[i + 1])
            
            # 创建会议时间映射
            meetings = budget_df[time_col].dropna().tolist()
            meeting_mapping = {}
            sorted_meetings = sorted(meetings)
            
            for i, meeting in enumerate(sorted_meetings):
                if i == 0:
                    meeting_mapping[meeting] = "初始"
                elif i == 1:
                    meeting_mapping[meeting] = "第一次"
                elif i == 2:
                    meeting_mapping[meeting] = "第二次"
                elif i == 3:
                    meeting_mapping[meeting] = "第三次"
                else:
                    meeting_mapping[meeting] = "第{}次".format(i)
            
            # 创建节点描述映射
            node_descriptions = {}
            for meeting in meetings:
                simplified_meeting = meeting_mapping[meeting]
                for i, project_col in enumerate(project_cols):
                    project_name = project_col
                    description = ""
                    
                    if i < len(description_cols):
                        desc_col = description_cols[i]
                        desc_value = budget_df[budget_df[time_col] == meeting][desc_col].iloc[0]
                        if pd.notnull(desc_value):
                            description = str(desc_value)
                    
                    if description:
                        node_name = "{}（{}）".format(project_name, simplified_meeting)
                        node_descriptions[node_name] = description
            
            return node_descriptions
            
        except Exception as e:
            self.logger.error("读取预算文件时出错: {}".format(e))
            return {}
    
    def create_node_with_style(self, node_name, node_descriptions=None, project_colors=None):
        """创建节点并设置样式"""
        import re
        
        node = {"name": node_name}
        
        # 判断是否为资源池节点
        pattern = r'^资源池[一二三四五六七八九十①②③④⑤⑥⑦⑧⑨⑩\d]+$'
        if bool(re.match(pattern, str(node_name))):
            node["itemStyle"] = {"color": "#B0B0B0"}
        elif project_colors:
            project_name = node_name.split('（')[0] if '（' in node_name else node_name
            if project_name in project_colors:
                node["itemStyle"] = {"color": project_colors[project_name]}
        
        if node_descriptions and node_name in node_descriptions:
            node["description"] = node_descriptions[node_name]
        
        return node
    
    def get_chart_title(self, budget_path):
        """生成桑基图标题"""
        if budget_path and os.path.exists(budget_path):
            # 如果有预算文件，使用预算文件名
            base_name = os.path.splitext(os.path.basename(budget_path))[0]
            return "{}-桑基图".format(base_name)
        else:
            # 如果没有预算文件，使用默认标题
            return "桑基图"
    
    def send_feishu_notification(self, html_file_path, budget_file_name):
        """发送飞书通知"""
        webhook_url = "https://open.w.cnooc.com.cn/open-apis/bot/v2/hook/351527be-80cb-4ba5-8c57-7925098ef1e0"
        
        # 对文件名进行URL编码，确保中文链接可以正确点击
        encoded_filename = urllib.parse.quote(os.path.basename(html_file_path))
        
        message = {
            "msg_type": "text",
            "content": {
                "text": "📊 桑基图生成完成！\n\n文件名：{}\n访问链接：http://10.77.79.147:8000/sankey/{}".format(
                    budget_file_name, encoded_filename
                )
            }
        }
        
        try:
            response = requests.post(webhook_url, json=message, timeout=10)
            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 0:
                    self.logger.info("飞书通知发送成功")
                else:
                    self.logger.error("飞书通知发送失败: {}".format(result.get("msg")))
            else:
                self.logger.error("飞书通知发送失败: HTTP {}".format(response.status_code))
        except Exception as e:
            self.logger.error("发送飞书通知时出错: {}".format(e))
    
    def generate_sankey_chart(self, edges_path, output_html_path, budget_path=None):
        """生成桑基图"""
        try:
            # 读取边表数据
            edges_df = pd.read_excel(edges_path)
            
            # 检查是否有value列，如果没有则尝试其他可能的列名
            value_col = None
            possible_value_cols = ['value', 'Value', 'VALUE', '数值', '金额', '数量', '流量']
            
            for col in possible_value_cols:
                if col in edges_df.columns:
                    value_col = col
                    break
            
            if value_col is None:
                self.logger.error("Excel文件中未找到数值列，请确保包含以下列之一: {}".format(possible_value_cols))
                return False
            
            self.logger.info("使用数值列: {}".format(value_col))
            valid_df = edges_df[(edges_df[value_col].notnull()) & (edges_df[value_col] > 0)]
            
            if len(valid_df) == 0:
                self.logger.warning("没有有效数据")
                return False
            
            # 加载节点描述
            node_descriptions = {}
            if budget_path and os.path.exists(budget_path):
                node_descriptions = self.load_project_descriptions(budget_path)
            
            # 创建节点
            nodes_set = set(valid_df['source']).union(set(valid_df['target']))
            phases = self.extract_phases_from_nodes(list(nodes_set))
            projects = self.extract_projects_from_nodes(list(nodes_set))
            
            # 为项目分配颜色
            project_colors = {}
            for i, project in enumerate(projects):
                project_colors[project] = COLOR_PALETTE[i % len(COLOR_PALETTE)]
            
            # 创建带颜色的节点
            nodes = [self.create_node_with_style(node_name, node_descriptions, project_colors) for node_name in sorted(nodes_set)]
            
            # 创建链接
            links = []
            for _, row in valid_df.iterrows():
                links.append({
                    "source": row['source'],
                    "target": row['target'],
                    "value": float(row[value_col])
                })
            
            # 创建桑基图
            c = (
                Sankey(init_opts=opts.InitOpts(width="100%", height="100vh", page_title="动态桑基图"))
                .add(
                    "预算流向分析",
                    nodes=nodes,
                    links=links,
                    orient="horizontal",
                    node_align="justify",
                    node_gap=15,
                    node_width=15,
                    linestyle_opt=opts.LineStyleOpts(
                        opacity=0.6,
                        curve=0.5,
                        color="source"
                    ),
                    label_opts=opts.LabelOpts(
                        position="right",
                        formatter="{b}",
                        font_size=9
                    ),
                    itemstyle_opts=opts.ItemStyleOpts(
                        border_width=1,
                        border_color="#ccc",
                        opacity=0.9
                    )
                )
                .set_global_opts(
                    title_opts=opts.TitleOpts(
                        title=self.get_chart_title(budget_path),
                        pos_left="center",
                        title_textstyle_opts=opts.TextStyleOpts(font_size=18)
                    ),
                    tooltip_opts=opts.TooltipOpts(
                        trigger="item",
                        trigger_on="mousemove",
                        formatter="{b}: {c}"
                    ),
                    legend_opts=opts.LegendOpts(is_show=False),
                    toolbox_opts=opts.ToolboxOpts(
                        is_show=True,
                        feature={
                            "saveAsImage": {"title": "保存为图片"}
                        }
                    )
                )
            )
            
            # 生成HTML内容
            html_content = c.render_embed()
            
            # 如果有节点描述，添加弹窗功能
            if node_descriptions:
                full_html = self.create_html_with_popup(html_content, node_descriptions)
                with open(output_html_path, 'w', encoding='utf-8') as f:
                    f.write(full_html)
            else:
                c.render(output_html_path)
            
            self.logger.info("桑基图已生成: {}".format(output_html_path))
            
            # 发送飞书通知
            if budget_path:
                budget_name = os.path.splitext(os.path.basename(budget_path))[0]
            else:
                budget_name = "未知文件"
            
            self.send_feishu_notification(output_html_path, budget_name)
            
            return True
            
        except Exception as e:
            self.logger.error("生成桑基图时出错: {}".format(e))
            return False
    
    def create_html_with_popup(self, echarts_html, node_descriptions):
        """创建包含弹窗功能的完整HTML"""
        descriptions_js = "{\n"
        for node_name, desc in node_descriptions.items():
            escaped_desc = desc.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
            descriptions_js += '    "{}": "{}",\n'.format(node_name, escaped_desc)
        descriptions_js += "}"
        
        html_template = """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>动态桑基图-带项目描述</title>
    <style>
        * {{ box-sizing: border-box; }}
        body {{ margin: 0; padding: 0; font-family: Arial, sans-serif; background-color: #f5f5f5; height: 100vh; overflow: hidden; }}
        .container {{ background: white; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); padding: 10px; margin: 5px; height: calc(100vh - 10px); display: flex; flex-direction: column; }}
        .chart-container {{ flex: 1; min-height: 0; }}
        .modal {{ display: none; position: fixed; z-index: 1000; left: 0; top: 0; width: 100%; height: 100%; background-color: rgba(0,0,0,0.5); }}
        .modal-content {{ background-color: #fefefe; margin: 5% auto; padding: 20px; border-radius: 8px; width: 80%; max-width: 600px; box-shadow: 0 4px 20px rgba(0,0,0,0.3); position: relative; }}
        .close {{ color: #aaa; float: right; font-size: 28px; font-weight: bold; cursor: pointer; position: absolute; right: 15px; top: 10px; }}
        .close:hover, .close:focus {{ color: #000; text-decoration: none; }}
        .modal-title {{ font-size: 18px; font-weight: bold; margin-bottom: 15px; color: #333; border-bottom: 2px solid #4CAF50; padding-bottom: 10px; }}
        .modal-description {{ font-size: 14px; line-height: 1.6; color: #666; white-space: pre-line; }}
        .no-description {{ color: #999; font-style: italic; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="chart-container">
            {echarts_html}
        </div>
    </div>
    
    <div id="descriptionModal" class="modal">
        <div class="modal-content">
            <span class="close">&times;</span>
            <div class="modal-title" id="modalTitle">项目描述</div>
            <div class="modal-description" id="modalDescription"></div>
        </div>
    </div>

    <script>
        const nodeDescriptions = {descriptions_js};
        const modal = document.getElementById('descriptionModal');
        const modalTitle = document.getElementById('modalTitle');
        const modalDescription = document.getElementById('modalDescription');
        const closeBtn = document.getElementsByClassName('close')[0];
        
        function showProjectDescription(nodeName) {{
            const description = nodeDescriptions[nodeName];
            modalTitle.textContent = nodeName || '未知节点';
            if (description) {{
                modalDescription.textContent = description;
                modalDescription.className = 'modal-description';
            }} else {{
                modalDescription.textContent = '暂无节点描述信息';
                modalDescription.className = 'modal-description no-description';
            }}
            modal.style.display = 'block';
        }}
        
        function closeModal() {{ modal.style.display = 'none'; }}
        
        closeBtn.onclick = closeModal;
        window.onclick = function(event) {{ if (event.target === modal) {{ closeModal(); }} }}
        
        document.addEventListener('keydown', function(event) {{
            if (event.key === 'Escape') {{ closeModal(); }}
        }});
        
        document.addEventListener('DOMContentLoaded', function() {{
            setTimeout(function() {{
                const chartContainers = document.querySelectorAll('[id^="chart_"], .chart-container');
                let chart = null;
                for (let container of chartContainers) {{
                    chart = echarts.getInstanceByDom(container);
                    if (chart) {{ break; }}
                }}
                if (chart) {{
                    chart.on('click', function(params) {{
                        if (params.componentType === 'series' && params.dataType === 'node') {{
                            showProjectDescription(params.data.name);
                        }}
                    }});
                }}
            }}, 2000);
        }});
    </script>
</body>
</html>"""
        
        return html_template.format(echarts_html=echarts_html, descriptions_js=descriptions_js)
    
    def process_file(self, file_path):
        """处理Excel文件"""
        try:
            file_name = os.path.basename(file_path)
            self.logger.info("处理文件: {}".format(file_name))
            
            # 生成输出文件名
            output_name = "sankey_{}.html".format(file_name.replace('.xlsx', ''))
            output_path = os.path.join(self.output_dir, output_name)
            
            # 生成桑基图
            success = self.generate_sankey_chart(file_path, output_path, file_path)
            
            if success:
                self.logger.info("成功生成桑基图: {}".format(output_name))
                
                # 删除已处理的Excel文件，避免重复生成
                try:
                    os.remove(file_path)
                    self.logger.info("已删除Excel文件: {}".format(file_name))
                except Exception as e:
                    self.logger.warning("删除Excel文件失败: {}, 错误: {}".format(file_name, e))
                
                return True
            else:
                self.logger.error("生成桑基图失败: {}".format(file_name))
                return False
                
        except Exception as e:
            self.logger.error("处理文件时出错: {}".format(e))
            return False
    
    def poll_files(self):
        """轮询文件变化"""
        self.logger.info("开始轮询目录: {} (间隔: {}秒)".format(self.watch_dir, self.poll_interval))

        while self.running:
            try:
                if self.find_xlsx_files():
                    self.logger.info("检测到文件变化: 目录内存在xlsx文件")
                    self.process_directory_once()
                time.sleep(self.poll_interval)
            except Exception as e:
                self.logger.error("轮询过程中出错: {}".format(e))
                time.sleep(self.poll_interval)
    
    def start(self):
        """启动服务"""
        self.running = True
        self.logger.info("桑基图服务启动")
        
        # 设置信号处理
        def signal_handler(signum, frame):
            self.logger.info("接收到停止信号，正在关闭服务...")
            self.stop()
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # 启动轮询线程
        poll_thread = threading.Thread(target=self.poll_files)
        poll_thread.daemon = True
        poll_thread.start()
        
        try:
            # 主线程保持运行
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()
    
    def stop(self):
        """停止服务"""
        self.running = False
        self.logger.info("桑基图服务已停止")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="桑基图生成服务")
    parser.add_argument("--watch-dir", default="/home/cnooc/file/excel", help="监控目录")
    parser.add_argument("--output-dir", default="/home/cnooc/file/sankey", help="输出目录")
    parser.add_argument("--poll-interval", type=int, default=2, help="轮询间隔(秒)")
    parser.add_argument("--log-file", default="/home/cnooc/python_app/sankey_service.log", help="日志文件")
    
    args = parser.parse_args()
    
    # 创建服务实例
    service = SankeyService(
        watch_dir=args.watch_dir,
        output_dir=args.output_dir,
        poll_interval=args.poll_interval,
        log_file=args.log_file
    )
    
    # 启动服务
    service.start()

if __name__ == "__main__":
    main()
