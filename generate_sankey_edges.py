#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
桑基图边表数据生成脚本 - 修正版
处理包含项目-描述交替列结构的数据文件

输入文件：budget_four_meetings_new.xlsx（包含项目-描述交替列结构）
输出文件：sankey_edges_ultra_perfect.xlsx（包含正确的项目描述信息）

脚本功能：
- 按照固定模式识别列（第1列会议时间，第2列开始项目-描述交替，最后一列总预算）
- 动态读取会议时间，不硬编码版本别名
- 精确判断项目内边（同一项目不同时间）才添加描述
- 正确处理包含"资源池"字样的项目名称
"""

import pandas as pd
import os
import re
import argparse

def is_pool(name):
    """判断是否为资源池节点"""
    name = str(name)
    # 精确匹配：资源池 + 中文数字或阿拉伯数字
    pattern = r'^资源池[一二三四五六七八九十①②③④⑤⑥⑦⑧⑨⑩\d]+$'
    return bool(re.match(pattern, name))

def extract_project(name):
    """从节点名称中提取项目名称"""
    name = str(name)
    if '（' in name and '）' in name:
        return name.split('（')[0]
    return name

def is_same_project_edge(source, target):
    """判断是否为同一项目的不同时间边"""
    if is_pool(source) or is_pool(target):
        return False
    
    source_project = extract_project(source)
    target_project = extract_project(target)
    
    return source_project == target_project and source_project != ""

def get_description(project, alias, project_to_description, alias_to_meeting, meetings, budget_df, time_col):
    """获取项目在指定版本的项目描述"""
    if project not in project_to_description:
        return ""
    
    desc_col = project_to_description[project]
    meeting = alias_to_meeting.get(alias, "")
    if not meeting or meeting not in meetings:
        return ""
    
    val = budget_df[budget_df[time_col] == meeting][desc_col].iloc[0]
    return str(val) if pd.notnull(val) else ""

def generate_sankey_edges(input_file, output_file):
    """生成桑基图边表数据"""
    
    print("生成桑基图边表数据 - 修正版")
    print("=" * 60)
    
    # 读取输入文件
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"输入文件不存在: {input_file}")
    
    budget_df = pd.read_excel(input_file)
    print(f"原始数据形状: {budget_df.shape}")
    
    # 按照固定模式识别列
    time_col = budget_df.columns[0]  # 第1列：会议时间
    project_cols = [budget_df.columns[i] for i in range(1, len(budget_df.columns) - 1, 2)]  # 偶数位置：项目列
    description_cols = [budget_df.columns[i] for i in range(2, len(budget_df.columns) - 1, 2)]  # 奇数位置：描述列
    total_budget_col = budget_df.columns[-1]  # 最后一列：总预算
    
    print(f"会议时间列: {time_col}")
    print(f"项目列 ({len(project_cols)}个): {project_cols}")
    print(f"描述列 ({len(description_cols)}个): {description_cols}")
    print(f"总预算列: {total_budget_col}")
    
    # 从实际数据中读取会议时间
    meetings = budget_df[time_col].dropna().tolist()
    print(f"实际会议时间: {meetings}")
    
    # 动态生成版本别名（基于实际会议时间）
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
            # 如果都不匹配，使用序号
            version_aliases[meeting] = f"第{meetings.index(meeting)+1}次"
    
    print(f"动态生成的版本别名: {version_aliases}")
    
    # 反向映射：别名到完整会议名
    alias_to_meeting = {v: k for k, v in version_aliases.items()}
    
    # 创建项目名称到描述列的映射
    project_to_description = {}
    for i, project_col in enumerate(project_cols):
        project_to_description[project_col] = description_cols[i]
    
    print(f"项目-描述映射: {project_to_description}")
    
    # 中文数字映射
    chinese_numerals = ['一', '二', '三', '四', '五', '六', '七', '八', '九', '十']
    
    # 生成桑基图边表数据
    edges = []
    
    print(f"\n生成边表数据:")
    
    # 遍历每个项目
    for project_col in project_cols:
        project_name = project_col
        print(f"\n处理项目: {project_name}")
        
        # 获取该项目在各会议的预算值
        project_values = {}
        for meeting in meetings:
            value = budget_df[budget_df[time_col] == meeting][project_col].iloc[0]
            project_values[meeting] = value
            print(f"  {meeting}: {value}")
        
        # 生成项目内部的版本间流动
        for i in range(len(meetings) - 1):
            from_meeting = meetings[i]
            to_meeting = meetings[i + 1]
            
            from_alias = version_aliases.get(from_meeting, from_meeting)
            to_alias = version_aliases.get(to_meeting, to_meeting)
            
            from_value = project_values[from_meeting]
            to_value = project_values[to_meeting]
            
            print(f"    处理: {from_meeting} → {to_meeting}")
            print(f"    别名: {from_alias} → {to_alias}")
            
            # 主要流动（取较小值）
            main_flow = min(from_value, to_value)
            if main_flow > 0:
                source_node = f"{project_name}（{from_alias}）"
                target_node = f"{project_name}（{to_alias}）"
                
                # 只有同一项目不同时间才写描述
                if is_same_project_edge(source_node, target_node):
                    description = get_description(project_name, from_alias, project_to_description, alias_to_meeting, meetings, budget_df, time_col)
                    print(f"      项目内边: {from_alias} → {to_alias} = {main_flow}")
                else:
                    description = ""
                    print(f"      非项目内边: {from_alias} → {to_alias} = {main_flow}")
                
                edges.append({
                    "source": source_node,
                    "target": target_node,
                    "value": main_flow,
                    "description": description
                })
            
            # 差异流动（通过资源池）
            if from_value > to_value:
                # 多余部分流入资源池
                excess = from_value - to_value
                if excess > 0:
                    resource_pool = f"资源池{chinese_numerals[i]}"
                    source_node = f"{project_name}（{from_alias}）"
                    # 流向资源池：不写描述
                    edges.append({
                        "source": source_node,
                        "target": resource_pool,
                        "value": excess,
                        "description": ""
                    })
                    print(f"      多余流入: {from_alias} → {resource_pool} = {excess}")
            elif to_value > from_value:
                # 不足部分从资源池流出
                deficit = to_value - from_value
                if deficit > 0:
                    resource_pool = f"资源池{chinese_numerals[i]}"
                    target_node = f"{project_name}（{to_alias}）"
                    # 从资源池流出：不写描述
                    edges.append({
                        "source": resource_pool,
                        "target": target_node,
                        "value": deficit,
                        "description": ""
                    })
                    print(f"      不足流出: {resource_pool} → {to_alias} = {deficit}")
    
    # 生成边表DataFrame
    edges_df = pd.DataFrame(edges)
    
    print(f"\n生成的边表数据:")
    print(f"边数: {len(edges_df)}")
    print(f"列名: {list(edges_df.columns)}")
    
    # 统计描述情况
    with_desc = len(edges_df[edges_df['description'].str.len() > 0])
    without_desc = len(edges_df[edges_df['description'].str.len() == 0])
    print(f"有描述的边数: {with_desc}")
    print(f"无描述的边数: {without_desc}")
    
    # 验证项目内边
    project_edges = edges_df[edges_df.apply(lambda row: is_same_project_edge(row['source'], row['target']), axis=1)]
    print(f"项目内边数: {len(project_edges)}")
    print(f"项目内边有描述数: {len(project_edges[project_edges['description'].str.len() > 0])}")
    
    # 验证资源池边
    pool_edges = edges_df[
        (edges_df['source'].str.contains('资源池', na=False)) | 
        (edges_df['target'].str.contains('资源池', na=False))
    ]
    print(f"资源池边数: {len(pool_edges)}")
    print(f"资源池边有描述数: {len(pool_edges[pool_edges['description'].str.len() > 0])}")
    
    # 显示前几条数据
    print(f"\n前10条数据预览:")
    print(edges_df.head(10).to_string(index=False))
    
    # 保存边表
    edges_df.to_excel(output_file, index=False)
    print(f"\n✅ 桑基图边表已保存: {output_file}")
    
    return edges_df

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='生成桑基图边表数据')
    parser.add_argument('-i', '--input', default='budget_four_meetings_new.xlsx', 
                       help='输入文件路径 (默认: budget_four_meetings_new.xlsx)')
    parser.add_argument('-o', '--output', default='sankey_edges_ultra_perfect.xlsx', 
                       help='输出文件路径 (默认: sankey_edges_ultra_perfect.xlsx)')
    
    args = parser.parse_args()
    
    try:
        edges_df = generate_sankey_edges(args.input, args.output)
        print(f"\n🎉 成功生成桑基图边表数据!")
        print(f"输入文件: {args.input}")
        print(f"输出文件: {args.output}")
        print(f"边数: {len(edges_df)}")
        
    except Exception as e:
        print(f"❌ 生成失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()