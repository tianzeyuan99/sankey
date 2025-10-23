#!/usr/bin/env python3
"""
动态桑基图生成脚本 - 带项目描述弹窗版
根据sankey_edges.xlsx边表数据和budget.xlsx项目描述生成带弹窗的桑基图
支持点击项目节点查看详细描述
"""

import os
import pandas as pd
from pyecharts.charts import Sankey
from pyecharts import options as opts
import argparse
import re

def load_project_descriptions(budget_file):
    """从预算文件中加载项目描述信息"""
    if not os.path.exists(budget_file):
        print(f"警告: 预算文件 '{budget_file}' 不存在，将跳过描述功能")
        return {}
    
    try:
        budget_df = pd.read_excel(budget_file)
        print(f"读取预算文件: {budget_file}")
        
        # 按照固定模式识别列
        time_col = budget_df.columns[0]  # 第1列：会议时间
        project_cols = [budget_df.columns[i] for i in range(1, len(budget_df.columns) - 1, 2)]  # 偶数位置：项目列
        description_cols = [budget_df.columns[i] for i in range(2, len(budget_df.columns) - 1, 2)]  # 奇数位置：描述列
        
        # 创建项目名称到描述的映射（使用最后一次会议的描述）
        meetings = budget_df[time_col].dropna().tolist()
        last_meeting = meetings[-1]
        
        project_descriptions = {}
        for i, project_col in enumerate(project_cols):
            project_name = project_col
            desc_col = description_cols[i]
            
            # 获取最后一次会议的描述
            last_description = budget_df[budget_df[time_col] == last_meeting][desc_col].iloc[0]
            if pd.notnull(last_description):
                project_descriptions[project_name] = str(last_description)
        
        print(f"加载项目描述: {len(project_descriptions)} 个项目")
        return project_descriptions
        
    except Exception as e:
        print(f"读取预算文件时出错: {e}")
        return {}

def extract_project_from_node(node_name):
    """从节点名称中提取项目名称"""
    if '（' in node_name and '）' in node_name:
        return node_name.split('（')[0]
    return node_name

def is_resource_pool(node_name):
    """判断是否为资源池节点"""
    pattern = r'^资源池[一二三四五六七八九十①②③④⑤⑥⑦⑧⑨⑩\d]+$'
    return bool(re.match(pattern, str(node_name)))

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

def create_node_with_style(node_name, project_descriptions):
    """创建节点并设置样式，包含项目描述信息"""
    node = {"name": node_name}
    
    # 设置颜色
    if is_resource_pool(node_name):
        node["itemStyle"] = {"color": "#B0B0B0"}
    
    # 添加项目描述信息
    project_name = extract_project_from_node(node_name)
    if project_name in project_descriptions:
        node["description"] = project_descriptions[project_name]
        node["project_name"] = project_name
    
    return node

def generate_sankey_chart(edges_path, budget_path, output_html_path, width="1800px", height="1000px"):
    """根据桑基图边表数据和预算文件生成带弹窗的动态桑基图"""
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
        
        # 加载项目描述
        project_descriptions = load_project_descriptions(budget_path)
        
        # 创建节点
        nodes_set = set(valid_df['source']).union(set(valid_df['target']))
        nodes = [create_node_with_style(node_name, project_descriptions) for node_name in sorted(nodes_set)]
        
        # 提取阶段和项目信息
        phases = extract_phases_from_nodes(list(nodes_set))
        projects = extract_projects_from_nodes(list(nodes_set))
        
        print(f"发现阶段: {phases}")
        print(f"发现项目: {len(projects)} 个")
        print(f"节点总数: {len(nodes)} 个")
        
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
            Sankey(init_opts=opts.InitOpts(width=width, height=height, page_title="动态桑基图-带项目描述"))
            .add(
                "预算流向分析",
                nodes=nodes,
                links=links,
                orient="horizontal",
                node_align="justify",
                node_gap=20,
                node_width=20,
                linestyle_opt=opts.LineStyleOpts(
                    opacity=0.6,
                    curve=0.5,
                    color="source"
                ),
                label_opts=opts.LabelOpts(
                    position="right",
                    formatter="{b}",
                    font_size=10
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
                        "saveAsImage": {"title": "保存为图片"},
                        "restore": {"title": "重置"},
                        "dataView": {"title": "数据视图", "readOnly": False}
                    }
                )
            )
        )
        
        # 生成HTML内容
        html_content = c.render_embed()
        
        # 创建带弹窗的完整HTML
        full_html = create_html_with_popup(html_content, project_descriptions, nodes)
        
        # 保存HTML文件
        with open(output_html_path, 'w', encoding='utf-8') as f:
            f.write(full_html)
        
        print(f"✅ 带弹窗的桑基图已生成: {output_html_path}")
        
        # 检查文件大小
        file_size = os.path.getsize(output_html_path)
        print(f"文件大小: {file_size} 字节")
        
        return True
        
    except Exception as e:
        print(f"❌ 生成桑基图时出错: {e}")
        import traceback
        traceback.print_exc()
        return False

def create_html_with_popup(echarts_html, project_descriptions, nodes):
    """创建包含弹窗功能的完整HTML"""
    
    # 将项目描述转换为JavaScript对象
    descriptions_js = "{\n"
    for project, desc in project_descriptions.items():
        # 转义特殊字符
        escaped_desc = desc.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
        descriptions_js += f'    "{project}": "{escaped_desc}",\n'
    descriptions_js += "}"
    
    # 创建节点描述映射
    node_descriptions_js = "{\n"
    for node in nodes:
        if 'description' in node and node['description']:
            escaped_desc = node['description'].replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
            node_descriptions_js += f'    "{node["name"]}": "{escaped_desc}",\n'
    node_descriptions_js += "}"
    
    html_template = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>动态桑基图-带项目描述</title>
    <style>
        body {{
            margin: 0;
            padding: 0;
            font-family: Arial, sans-serif;
            background-color: #f5f5f5;
        }}
        
        .container {{
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            padding: 20px;
            margin: 20px;
        }}
        
        #chart {{
            width: 100%;
            height: 800px;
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
        <div id="chart"></div>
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
        // 项目描述数据
        const projectDescriptions = {descriptions_js};
        const nodeDescriptions = {node_descriptions_js};
        
        // 获取弹窗元素
        const modal = document.getElementById('descriptionModal');
        const modalTitle = document.getElementById('modalTitle');
        const modalDescription = document.getElementById('modalDescription');
        const closeBtn = document.getElementsByClassName('close')[0];
        
        // 显示弹窗
        function showProjectDescription(nodeName) {{
            console.log('点击节点:', nodeName);
            
            // 优先使用节点描述，其次使用项目描述
            let description = nodeDescriptions[nodeName];
            let projectName = nodeName;
            
            if (!description) {{
                projectName = extractProjectName(nodeName);
                description = projectDescriptions[projectName];
            }}
            
            modalTitle.textContent = projectName || '未知项目';
            
            if (description) {{
                modalDescription.textContent = description;
                modalDescription.className = 'modal-description';
            }} else {{
                modalDescription.textContent = '暂无项目描述信息';
                modalDescription.className = 'modal-description no-description';
            }}
            
            modal.style.display = 'block';
        }}
        
        // 从节点名称中提取项目名称
        function extractProjectName(nodeName) {{
            if (nodeName.includes('（') && nodeName.includes('）')) {{
                return nodeName.split('（')[0];
            }}
            return nodeName;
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
    </script>
    
    {echarts_html}
    
    <script>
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
    parser = argparse.ArgumentParser(description="根据Excel边表数据和预算文件生成带项目描述弹窗的桑基图")
    parser.add_argument("-e", "--edges", default="sankey_edges_ultra_perfect.xlsx", help="输入Excel边表文件")
    parser.add_argument("-b", "--budget", default="budget_four_meetings_new.xlsx", help="输入预算文件（包含项目描述）")
    parser.add_argument("-o", "--output", default="sankey_with_popup.html", help="输出HTML文件")
    parser.add_argument("-d", "--directory", default="/Users/tianzeyuan/Desktop/预算桑基图数据", help="数据目录")
    parser.add_argument("--width", default="1800px", help="图表宽度")
    parser.add_argument("--height", default="1000px", help="图表高度")
    parser.add_argument("-v", "--verbose", action="store_true", help="显示详细信息")

    args = parser.parse_args()

    edges_path = os.path.join(args.directory, args.edges)
    budget_path = os.path.join(args.directory, args.budget)
    output_path = os.path.join(args.directory, args.output)

    if args.verbose:
        print(f"边表文件: {edges_path}")
        print(f"预算文件: {budget_path}")
        print(f"输出文件: {output_path}")
        print(f"图表尺寸: {args.width} x {args.height}")

    success = generate_sankey_chart(edges_path, budget_path, output_path, args.width, args.height)
    
    if success:
        print("\n🎉 带弹窗的桑基图生成完成！")
        print(f"📁 文件位置: {output_path}")
        print("💡 双击HTML文件即可在浏览器中查看")
        print("🖱️  点击项目节点可查看详细描述")
    else:
        print("\n❌ 桑基图生成失败")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
