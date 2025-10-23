#!/usr/bin/env python3
"""
动态桑基图生成脚本 - 修复版
根据sankey_edges.xlsx边表数据生成桑基图，支持任意项目数和会议数
修复了节点描述弹窗功能，支持动态会议次数和自动列识别
"""

import os
import pandas as pd
from pyecharts.charts import Sankey
from pyecharts import options as opts
import argparse
import re

# 颜色调色板 - 柔和且对比度适中的颜色
COLOR_PALETTE = [
    "#5470c6",  # 蓝色
    "#91cc75",  # 绿色
    "#fac858",  # 黄色
    "#ee6666",  # 红色
    "#73c0de",  # 青色
    "#3ba272",  # 深绿
    "#fc8452",  # 橙色
    "#9a60b4",  # 紫色
    "#ea7ccc",  # 粉色
    "#5d7092",  # 灰蓝
    "#6e9ef1",  # 浅蓝
    "#f6c555",  # 金黄
    "#ef6567",  # 浅红
    "#95d475",  # 浅绿
    "#f7a35c",  # 浅橙
    "#8085e9",  # 浅紫
    "#f15c80",  # 浅粉
    "#e4d354",  # 浅黄
    "#2b908f",  # 青绿
    "#f45b5b"   # 深红
]

def extract_phases_from_nodes(nodes):
    """从节点名称中提取会议阶段"""
    phases = set()
    for node in nodes:
        if '（' in node and '）' in node:
            phase = node.split('（')[1].split('）')[0]
            phases.add(phase)
    return sorted(list(phases))

def extract_projects_from_nodes(nodes):
    """从节点名称中提取项目名称"""
    projects = set()
    for node in nodes:
        if '（' in node and '）' in node:
            project = node.split('（')[0]
            projects.add(project)
    return sorted(list(projects))

def load_project_descriptions(budget_file):
    """从预算文件中加载所有节点的描述信息"""
    if not os.path.exists(budget_file):
        return {}
    
    try:
        budget_df = pd.read_excel(budget_file)
        time_col = budget_df.columns[0]  # 第1列：会议时间
        
        # 排除第1列（会议时间）和最后一列（总预算）
        data_cols = budget_df.columns[1:-1]
        
        # 按照固定模式识别列（项目-描述交替）
        project_cols = []
        description_cols = []
        
        # 从第2列开始，每两列为一组：项目列 + 描述列
        for i in range(0, len(data_cols), 2):
            if i < len(data_cols):
                project_cols.append(data_cols[i])  # 偶数位置：项目列
            if i + 1 < len(data_cols):
                description_cols.append(data_cols[i + 1])  # 奇数位置：描述列
        
        print(f"识别到项目列: {project_cols}")
        print(f"识别到描述列: {description_cols}")
        
        # 动态创建会议时间映射
        meetings = budget_df[time_col].dropna().tolist()
        meeting_mapping = {}
        
        # 按会议时间排序，确保顺序正确
        sorted_meetings = sorted(meetings)
        
        for i, meeting in enumerate(sorted_meetings):
            if i == 0:
                # 第一个会议通常是"初始"
                meeting_mapping[meeting] = "初始"
            elif i == 1:
                # 第二个会议是"第一次"
                meeting_mapping[meeting] = "第一次"
            elif i == 2:
                # 第三个会议是"第二次"
                meeting_mapping[meeting] = "第二次"
            elif i == 3:
                # 第四次会议是"第三次"
                meeting_mapping[meeting] = "第三次"
            else:
                # 更多会议按顺序编号
                meeting_mapping[meeting] = f"第{i}次"
        
        print(f"会议时间映射: {meeting_mapping}")
        
        # 创建节点描述映射
        node_descriptions = {}
        
        for meeting in meetings:
            simplified_meeting = meeting_mapping[meeting]
            
            # 为每个项目列找到对应的描述列（按索引匹配）
            for i, project_col in enumerate(project_cols):
                project_name = project_col
                description = ""
                
                # 按索引匹配对应的描述列
                if i < len(description_cols):
                    desc_col = description_cols[i]
                    desc_value = budget_df[budget_df[time_col] == meeting][desc_col].iloc[0]
                    if pd.notnull(desc_value):
                        description = str(desc_value)
                
                if description:
                    node_name = f"{project_name}（{simplified_meeting}）"
                    node_descriptions[node_name] = description
        
        return node_descriptions
        
    except Exception as e:
        print(f"读取预算文件时出错: {e}")
        import traceback
        traceback.print_exc()
        return {}

def is_resource_pool(node_name):
    """判断是否为资源池节点"""
    pattern = r'^资源池[一二三四五六七八九十①②③④⑤⑥⑦⑧⑨⑩\d]+$'
    return bool(re.match(pattern, str(node_name)))

def create_node_with_style(node_name, node_descriptions=None, project_colors=None):
    """创建节点并设置样式"""
    node = {"name": node_name}
    
    if is_resource_pool(node_name):
        # 资源池节点使用灰色
        node["itemStyle"] = {"color": "#B0B0B0"}
    elif project_colors:
        # 为项目节点分配颜色
        project_name = node_name.split('（')[0] if '（' in node_name else node_name
        if project_name in project_colors:
            node["itemStyle"] = {"color": project_colors[project_name]}
    
    # 添加节点描述信息
    if node_descriptions and node_name in node_descriptions:
        node["description"] = node_descriptions[node_name]
    
    return node

def generate_sankey_chart(edges_path, output_html_path, budget_path=None, width="100%", height="100vh"):
    """根据桑基图边表数据生成动态桑基图"""
    if not os.path.exists(edges_path):
        print(f"错误: 边表文件 '{edges_path}' 不存在。")
        return False

    try:
        # 读取边表数据
        edges_df = pd.read_excel(edges_path)
        print(f"读取边表: {len(edges_df)} 条边")
        
        # 过滤有效数据
        valid_df = edges_df[(edges_df['value'].notnull()) & (edges_df['value'] > 0)]
        print(f"有效数据: {len(valid_df)} 条边")
        
        if len(valid_df) == 0:
            print("❌ 没有有效数据")
            return False
        
        # 加载节点描述
        node_descriptions = {}
        if budget_path:
            node_descriptions = load_project_descriptions(budget_path)
            print(f"加载节点描述: {len(node_descriptions)} 个节点")
        
        # 创建节点
        nodes_set = set(valid_df['source']).union(set(valid_df['target']))
        
        # 提取阶段和项目信息
        phases = extract_phases_from_nodes(list(nodes_set))
        projects = extract_projects_from_nodes(list(nodes_set))
        
        print(f"发现阶段: {phases}")
        print(f"发现项目: {len(projects)} 个")
        print(f"节点总数: {len(nodes_set)} 个")
        
        # 为项目分配颜色
        project_colors = {}
        for i, project in enumerate(projects):
            project_colors[project] = COLOR_PALETTE[i % len(COLOR_PALETTE)]
        
        # 创建带颜色的节点
        nodes = [create_node_with_style(node_name, node_descriptions, project_colors) for node_name in sorted(nodes_set)]
        
        # 创建链接
        links = []
        for _, row in valid_df.iterrows():
            links.append({
                "source": row['source'],
                "target": row['target'],
                "value": float(row['value'])
            })
        
        print(f"创建链接: {len(links)} 条")
        
        # 创建桑基图
        c = (
            Sankey(init_opts=opts.InitOpts(width=width, height=height, page_title="动态桑基图"))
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
                    title=f"预算版本对比桑基图 ({len(phases)}次会议, {len(projects)}个项目)",
                    subtitle="主流直连 + 资源池差额补偿 | 点击项目节点查看详细描述",
                    pos_left="center",
                    title_textstyle_opts=opts.TextStyleOpts(font_size=16),
                    subtitle_textstyle_opts=opts.TextStyleOpts(font_size=12)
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
            full_html = create_html_with_popup(html_content, node_descriptions)
            with open(output_html_path, 'w', encoding='utf-8') as f:
                f.write(full_html)
        else:
            # 没有节点描述，直接渲染
            c.render(output_html_path)
        
        print(f"✅ 桑基图已生成: {output_html_path}")
        
        # 检查文件大小
        file_size = os.path.getsize(output_html_path)
        print(f"文件大小: {file_size} 字节")
        
        return True
        
    except Exception as e:
        print(f"❌ 生成桑基图时出错: {e}")
        import traceback
        traceback.print_exc()
        return False

def create_html_with_popup(echarts_html, node_descriptions):
    """创建包含弹窗功能的完整HTML"""
    
    # 将节点描述转换为JavaScript对象
    descriptions_js = "{\n"
    for node_name, desc in node_descriptions.items():
        # 转义特殊字符
        escaped_desc = desc.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
        descriptions_js += f'    "{node_name}": "{escaped_desc}",\n'
    descriptions_js += "}"
    
    html_template = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>动态桑基图-带项目描述</title>
    <style>
        * {{
            box-sizing: border-box;
        }}
        
        body {{
            margin: 0;
            padding: 0;
            font-family: Arial, sans-serif;
            background-color: #f5f5f5;
            height: 100vh;
            overflow: hidden;
        }}
        
        .container {{
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            padding: 10px;
            margin: 5px;
            height: calc(100vh - 10px);
            display: flex;
            flex-direction: column;
        }}
        
        .chart-container {{
            flex: 1;
            min-height: 0;
        }}
        
        /* 弹窗样式 */
        .modal {{
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.5);
        }}
        
        .modal-content {{
            background-color: #fefefe;
            margin: 5% auto;
            padding: 20px;
            border-radius: 8px;
            width: 80%;
            max-width: 600px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
            position: relative;
        }}
        
        .close {{
            color: #aaa;
            float: right;
            font-size: 28px;
            font-weight: bold;
            cursor: pointer;
            position: absolute;
            right: 15px;
            top: 10px;
        }}
        
        .close:hover,
        .close:focus {{
            color: #000;
            text-decoration: none;
        }}
        
        .modal-title {{
            font-size: 18px;
            font-weight: bold;
            margin-bottom: 15px;
            color: #333;
            border-bottom: 2px solid #4CAF50;
            padding-bottom: 10px;
        }}
        
        .modal-description {{
            font-size: 14px;
            line-height: 1.6;
            color: #666;
            white-space: pre-line;
        }}
        
        .no-description {{
            color: #999;
            font-style: italic;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="chart-container">
            {echarts_html}
        </div>
    </div>
    
    <!-- 弹窗 -->
    <div id="descriptionModal" class="modal">
        <div class="modal-content">
            <span class="close">&times;</span>
            <div class="modal-title" id="modalTitle">项目描述</div>
            <div class="modal-description" id="modalDescription"></div>
        </div>
    </div>

    <script>
        // 节点描述数据
        const nodeDescriptions = {descriptions_js};
        
        // 获取弹窗元素
        const modal = document.getElementById('descriptionModal');
        const modalTitle = document.getElementById('modalTitle');
        const modalDescription = document.getElementById('modalDescription');
        const closeBtn = document.getElementsByClassName('close')[0];
        
        // 显示弹窗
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
        
        // 关闭弹窗
        function closeModal() {{
            modal.style.display = 'none';
        }}
        
        // 事件监听
        closeBtn.onclick = closeModal;
        window.onclick = function(event) {{
            if (event.target === modal) {{
                closeModal();
            }}
        }}
        
        // 键盘ESC关闭
        document.addEventListener('keydown', function(event) {{
            if (event.key === 'Escape') {{
                closeModal();
            }}
        }});
        
        // 等待图表加载完成后绑定点击事件
        document.addEventListener('DOMContentLoaded', function() {{
            setTimeout(function() {{
                // 查找所有ECharts实例
                const chartContainers = document.querySelectorAll('[id^="chart_"], .chart-container');
                let chart = null;
                
                for (let container of chartContainers) {{
                    chart = echarts.getInstanceByDom(container);
                    if (chart) {{
                        console.log('找到图表实例:', container.id);
                        break;
                    }}
                }}
                
                if (chart) {{
                    console.log('图表已加载，绑定点击事件');
                    chart.on('click', function(params) {{
                        console.log('点击事件:', params);
                        // 只处理节点点击，不处理边点击
                        if (params.componentType === 'series' && params.dataType === 'node') {{
                            showProjectDescription(params.data.name);
                        }}
                    }});
                }} else {{
                    console.log('图表未找到');
                }}
            }}, 2000);
        }});
    </script>
</body>
</html>"""
    
    return html_template

def main():
    parser = argparse.ArgumentParser(description="根据Excel边表数据动态生成桑基图")
    parser.add_argument("-i", "--input", default="sankey_edges_ultra_perfect.xlsx", help="输入Excel边表文件")
    parser.add_argument("-b", "--budget", default="budget_four_meetings_new.xlsx", help="输入预算文件（包含项目描述）")
    parser.add_argument("-o", "--output", default="dynamic_sankey_diagram.html", help="输出HTML文件")
    parser.add_argument("-d", "--directory", default="/Users/tianzeyuan/Desktop/预算桑基图数据", help="数据目录")
    parser.add_argument("--width", default="100%", help="图表宽度")
    parser.add_argument("--height", default="100vh", help="图表高度")
    parser.add_argument("-v", "--verbose", action="store_true", help="显示详细信息")

    args = parser.parse_args()

    input_path = os.path.join(args.directory, args.input)
    budget_path = os.path.join(args.directory, args.budget)
    output_path = os.path.join(args.directory, args.output)

    if args.verbose:
        print(f"边表文件: {input_path}")
        print(f"预算文件: {budget_path}")
        print(f"输出文件: {output_path}")
        print(f"图表尺寸: {args.width} x {args.height}")

    success = generate_sankey_chart(input_path, output_path, budget_path, args.width, args.height)
    
    if success:
        print("\n🎉 桑基图生成完成！")
        print(f"📁 文件位置: {output_path}")
        print("💡 双击HTML文件即可在浏览器中查看")
        print("🖱️  点击项目节点可查看详细描述")
    else:
        print("\n❌ 桑基图生成失败")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
