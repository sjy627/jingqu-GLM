# -*- coding: utf-8 -*-
"""
文旅景区客流分析脚本
功能：分析景区客流数据，输出可视化图表、分析总结和高价值游客数据
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import rcParams
from datetime import datetime
import os
import warnings

warnings.filterwarnings('ignore')

# ==================== 配置参数 ====================
# 输入数据文件路径
DATA_FILE = "sample_data.csv"

# 输出目录
OUTPUT_DIR = "analysis_output"

# 节假日定义
HOLIDAYS = [
    '2024-01-01', '2024-02-10', '2024-02-11', '2024-02-12', '2024-02-13',
    '2024-02-14', '2024-02-15', '2024-02-16', '2024-02-17', '2024-03-08',
    '2024-03-09', '2024-03-10', '2024-04-04', '2024-04-05', '2024-04-06',
    '2024-05-01', '2024-05-02', '2024-05-03', '2024-05-04', '2024-05-05',
    '2024-06-08', '2024-06-09', '2024-06-10', '2024-10-01', '2024-10-02',
    '2024-10-03', '2024-10-04', '2024-10-05', '2024-10-06', '2024-10-07'
]

# 字体配置 - 适配打印
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.dpi'] = 150
plt.rcParams['savefig.dpi'] = 150
plt.rcParams['font.size'] = 10
plt.rcParams['axes.titlesize'] = 12
plt.rcParams['axes.labelsize'] = 10


# ==================== 配色方案 ====================
COLORS = {
    'primary': '#2E86AB',
    'secondary': '#A23B72',
    'tertiary': '#F18F01',
    'success': '#4CAF50',
    'warning': '#FFC107',
    'danger': '#F44336',
    'info': '#00BCD4',
    'dark': '#333333',
    'light': '#F5F5F5',
    'age_groups': ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7', '#DDA0DD', '#98D8C8']
}


# ==================== 数据处理模块 ====================
def load_data(file_path):
    """加载数据"""
    try:
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path, encoding='utf-8')
        elif file_path.endswith('.xlsx') or file_path.endswith('.xls'):
            df = pd.read_excel(file_path, engine='openpyxl')
        else:
            raise ValueError("不支持的文件格式，请使用CSV或Excel文件")
        
        print(f"✓ 成功加载数据：{len(df)} 条记录")
        return df
    except Exception as e:
        print(f"✗ 数据加载失败：{str(e)}")
        raise


def process_data(df):
    """数据清洗和转换"""
    print("\n正在进行数据处理...")
    
    df = df.copy()
    
    # 1. 数据类型转换
    df['入园日期'] = pd.to_datetime(df['入园日期'], errors='coerce')
    
    # 2. 日期拆分：周几
    df['周几'] = df['入园日期'].dt.day_name()
    df['周几中文'] = df['入园日期'].dt.dayofweek.map({
        0: '周一', 1: '周二', 2: '周三', 3: '周四', 
        4: '周五', 5: '周六', 6: '周日'
    })
    
    # 3. 是否节假日
    df['是否节假日'] = df['入园日期'].dt.strftime('%Y-%m-%d').isin(HOLIDAYS)
    df['是否节假日'] = df['是否节假日'].map({True: '节假日', False: '工作日'})
    
    # 4. 年龄分组
    def age_group(age):
        if pd.isna(age):
            return '未知'
        elif age < 18:
            return '18岁以下'
        elif age < 30:
            return '18-29岁'
        elif age < 40:
            return '30-39岁'
        elif age < 50:
            return '40-49岁'
        elif age < 60:
            return '50-59岁'
        else:
            return '60岁及以上'
    
    df['年龄段'] = df['年龄'].apply(age_group)
    
    # 5. 景点打卡拆分
    df['打卡景点列表'] = df['景点打卡'].fillna('').apply(lambda x: x.split('|') if x else [])
    df['打卡景点数'] = df['打卡景点列表'].apply(len)
    
    # 6. 异常数据过滤
    original_count = len(df)
    
    # 游玩时长<10分钟视为无效数据
    invalid_duration = df['游玩时长'] < 10
    df.loc[invalid_duration, '游玩时长'] = np.nan
    
    # 消费金额<0置0
    df['消费金额'] = df['消费金额'].apply(lambda x: max(0, x) if pd.notna(x) else x)
    
    # 移除关键字段缺失的行
    df = df.dropna(subset=['入园日期', '入园时段'])
    
    filtered_count = len(df)
    print(f"  - 原始数据：{original_count} 条")
    print(f"  - 过滤后：{filtered_count} 条 (移除 {original_count - filtered_count} 条无效数据)")
    
    return df


def analyze_attraction_visits(df):
    """统计各景点打卡次数"""
    all_attractions = []
    for spots in df['打卡景点列表']:
        all_attractions.extend(spots)
    
    attraction_counts = pd.Series(all_attractions).value_counts()
    return attraction_counts


# ==================== 分析模块 ====================
def analyze_trend(df):
    """客流趋势分析"""
    print("\n正在进行客流趋势分析...")
    
    # 日客流
    daily_counts = df.groupby('入园日期').size()
    
    # 周客流
    weekly_counts = df.groupby([df['入园日期'].dt.isocalendar().week, '是否节假日']).size().unstack(fill_value=0)
    
    # 月客流
    monthly_counts = df.groupby(df['入园日期'].dt.to_period('M')).size()
    
    # 节假日vs工作日对比
    holiday_comparison = df.groupby('是否节假日').agg({
        '游客ID': 'count',
        '消费金额': 'mean',
        '满意度评分': 'mean'
    }).rename(columns={'游客ID': '客流量', '消费金额': '人均消费', '满意度评分': '满意度'})
    
    return {
        'daily': daily_counts,
        'weekly': weekly_counts,
        'monthly': monthly_counts,
        'holiday_comparison': holiday_comparison
    }


def analyze_distribution(df):
    """客流分布分析"""
    print("正在进行客流分布分析...")
    
    # 入园时段高峰
    time_period_counts = df['入园时段'].value_counts()
    
    # 景点热度
    attraction_counts = analyze_attraction_visits(df)
    
    # 游客来源省份TOP10
    province_counts = df['来源省份'].value_counts()
    top10_provinces = province_counts.head(10)
    other_count = province_counts[10:].sum() if len(province_counts) > 10 else 0
    
    return {
        'time_period': time_period_counts,
        'attractions': attraction_counts,
        'provinces': top10_provinces,
        'other_provinces': other_count
    }


def analyze_consumption(df):
    """消费分析"""
    print("正在进行消费分析...")
    
    # 不同年龄段人均消费
    age_consumption = df.groupby('年龄段').agg({
        '消费金额': ['mean', 'sum', 'count'],
        '游玩时长': 'mean'
    }).round(2)
    age_consumption.columns = ['人均消费', '总消费', '人数', '平均游玩时长']
    age_consumption = age_consumption.sort_values('人均消费', ascending=False)
    
    # 不同省份人均消费
    province_consumption = df.groupby('来源省份').agg({
        '消费金额': ['mean', 'count']
    }).round(2)
    province_consumption.columns = ['人均消费', '人数']
    province_consumption = province_consumption.sort_values('人均消费', ascending=False)
    
    # 消费与游玩时长相关性
    valid_data = df[['消费金额', '游玩时长']].dropna()
    correlation = valid_data['消费金额'].corr(valid_data['游玩时长'])
    
    return {
        'by_age': age_consumption,
        'by_province': province_consumption,
        'correlation': correlation
    }


def analyze_experience(df):
    """体验分析"""
    print("正在进行体验分析...")
    
    # 满意度评分分布
    satisfaction_dist = df['满意度评分'].value_counts().sort_index()
    satisfaction_stats = df['满意度评分'].describe()
    
    # 高满意度游客行为特征 (评分>=4)
    high_satisfaction = df[df['满意度评分'] >= 4]
    low_satisfaction = df[df['满意度评分'] <= 2]
    
    high_sat_features = {
        'avg_duration': high_satisfaction['游玩时长'].mean(),
        'avg_consumption': high_satisfaction['消费金额'].mean(),
        'avg_spots': high_satisfaction['打卡景点数'].mean(),
        'count': len(high_satisfaction)
    }
    
    low_sat_features = {
        'avg_duration': low_satisfaction['游玩时长'].mean(),
        'avg_consumption': low_satisfaction['消费金额'].mean(),
        'avg_spots': low_satisfaction['打卡景点数'].mean(),
        'count': len(low_satisfaction)
    }
    
    return {
        'distribution': satisfaction_dist,
        'stats': satisfaction_stats,
        'high_satisfaction': high_sat_features,
        'low_satisfaction': low_sat_features
    }


# ==================== 可视化模块 ====================
def setup_chart_style():
    """设置图表样式"""
    plt.style.use('seaborn-v0_8-whitegrid')
    return plt.rcParams


def plot_trend_chart(df, daily_counts, output_dir):
    """客流趋势折线图"""
    fig, ax = plt.subplots(figsize=(14, 6))
    
    # 绘制日客流趋势
    ax.plot(daily_counts.index, daily_counts.values, 
            marker='o', markersize=4, linewidth=2, 
            color=COLORS['primary'], label='日客流量')
    
    # 标注节假日
    holiday_dates = df[df['是否节假日'] == '节假日']['入园日期'].unique()
    holiday_counts = daily_counts[daily_counts.index.isin(holiday_dates)]
    ax.scatter(holiday_counts.index, holiday_counts.values, 
               color=COLORS['danger'], s=100, zorder=5, 
               marker='*', label='节假日')
    
    # 添加均值线
    mean_val = daily_counts.mean()
    ax.axhline(y=mean_val, color=COLORS['tertiary'], linestyle='--', 
               linewidth=2, label=f'日均客流: {mean_val:.0f}')
    
    ax.set_xlabel('日期', fontsize=12)
    ax.set_ylabel('客流量 (人)', fontsize=12)
    ax.set_title('景区日客流量趋势图', fontsize=14, fontweight='bold')
    ax.legend(loc='upper right')
    ax.tick_params(axis='x', rotation=45)
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, '客流趋势图.png'), bbox_inches='tight')
    plt.close()
    print("  ✓ 已保存：客流趋势图.png")


def plot_attraction_chart(attraction_counts, output_dir):
    """景点热度柱状图"""
    top8 = attraction_counts.head(8)
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    bars = ax.bar(range(len(top8)), top8.values, 
                  color=COLORS['age_groups'][:len(top8)], 
                  edgecolor='white', linewidth=1.5)
    
    ax.set_xticks(range(len(top8)))
    ax.set_xticklabels(top8.index, fontsize=10)
    ax.set_xlabel('景点名称', fontsize=12)
    ax.set_ylabel('打卡次数', fontsize=12)
    ax.set_title('景点热度排行 TOP8', fontsize=14, fontweight='bold')
    
    # 添加数值标签
    for i, (bar, val) in enumerate(zip(bars, top8.values)):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 2,
                str(val), ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, '景点热度图.png'), bbox_inches='tight')
    plt.close()
    print("  ✓ 已保存：景点热度图.png")


def plot_province_pie(top10_provinces, other_count, output_dir):
    """游客来源省份饼图"""
    labels = list(top10_provinces.index)
    sizes = list(top10_provinces.values)
    
    if other_count > 0:
        labels.append('其他')
        sizes.append(other_count)
    
    fig, ax = plt.subplots(figsize=(10, 8))
    
    colors = plt.cm.Set3(np.linspace(0, 1, len(sizes)))
    
    wedges, texts, autotexts = ax.pie(
        sizes, labels=labels, autopct='%1.1f%%',
        colors=colors, startangle=90,
        textprops={'fontsize': 10}
    )
    
    for autotext in autotexts:
        autotext.set_color('white')
        autotext.set_fontweight('bold')
    
    ax.set_title('游客来源省份分布 TOP10', fontsize=14, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, '游客来源分布图.png'), bbox_inches='tight')
    plt.close()
    print("  ✓ 已保存：游客来源分布图.png")


def plot_consumption_scatter(df, output_dir):
    """消费-游玩时长散点图"""
    valid_data = df[['消费金额', '游玩时长', '年龄段']].dropna()
    
    age_order = ['18岁以下', '18-29岁', '30-39岁', '40-49岁', '50-59岁', '60岁及以上']
    age_colors = {age: COLORS['age_groups'][i % len(COLORS['age_groups'])] 
                  for i, age in enumerate(age_order)}
    
    fig, ax = plt.subplots(figsize=(12, 8))
    
    for age in age_order:
        age_data = valid_data[valid_data['年龄段'] == age]
        if len(age_data) > 0:
            ax.scatter(age_data['游玩时长'], age_data['消费金额'],
                      label=age, alpha=0.7, s=60,
                      color=age_colors.get(age, COLORS['primary']))
    
    # 添加趋势线
    z = np.polyfit(valid_data['游玩时长'], valid_data['消费金额'], 1)
    p = np.poly1d(z)
    x_line = np.linspace(valid_data['游玩时长'].min(), valid_data['游玩时长'].max(), 100)
    ax.plot(x_line, p(x_line), '--', color='red', linewidth=2, 
            label=f'趋势线 (相关系数: {valid_data["消费金额"].corr(valid_data["游玩时长"]):.2f})')
    
    ax.set_xlabel('游玩时长 (分钟)', fontsize=12)
    ax.set_ylabel('消费金额 (元)', fontsize=12)
    ax.set_title('消费金额与游玩时长关系图（按年龄段分组）', fontsize=14, fontweight='bold')
    ax.legend(loc='upper left', framealpha=0.9)
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, '消费游玩时长关系图.png'), bbox_inches='tight')
    plt.close()
    print("  ✓ 已保存：消费游玩时长关系图.png")


def plot_satisfaction_histogram(df, output_dir):
    """满意度评分分布直方图"""
    satisfaction_counts = df['满意度评分'].value_counts().sort_index()
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    colors = [COLORS['danger'] if x <= 2 else 
              COLORS['warning'] if x == 3 else 
              COLORS['success'] for x in satisfaction_counts.index]
    
    bars = ax.bar(satisfaction_counts.index, satisfaction_counts.values,
                  color=colors, edgecolor='white', linewidth=1.5)
    
    ax.set_xlabel('满意度评分', fontsize=12)
    ax.set_ylabel('人数', fontsize=12)
    ax.set_title('游客满意度评分分布', fontsize=14, fontweight='bold')
    ax.set_xticks(range(1, 6))
    ax.set_xticklabels(['1分', '2分', '3分', '4分', '5分'])
    
    # 添加数值标签
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, height + 1,
                f'{int(height)}', ha='center', va='bottom', fontsize=10)
    
    # 添加平均分
    avg_score = df['满意度评分'].mean()
    ax.axvline(x=avg_score, color=COLORS['primary'], linestyle='--', 
               linewidth=2, label=f'平均分: {avg_score:.2f}')
    ax.legend()
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, '满意度分布图.png'), bbox_inches='tight')
    plt.close()
    print("  ✓ 已保存：满意度分布图.png")


def generate_all_charts(df, output_dir):
    """生成所有图表"""
    print("\n正在生成可视化图表...")
    
    daily_counts = df.groupby('入园日期').size()
    attraction_counts = analyze_attraction_visits(df)
    province_counts = df['来源省份'].value_counts()
    top10_provinces = province_counts.head(10)
    other_count = province_counts[10:].sum() if len(province_counts) > 10 else 0
    
    plot_trend_chart(df, daily_counts, output_dir)
    plot_attraction_chart(attraction_counts, output_dir)
    plot_province_pie(top10_provinces, other_count, output_dir)
    plot_consumption_scatter(df, output_dir)
    plot_satisfaction_histogram(df, output_dir)


# ==================== 运营建议模块 ====================
def generate_recommendations(df, trend_data, dist_data, cons_data, exp_data):
    """生成运营建议"""
    print("\n正在生成运营建议...")
    
    recommendations = []
    
    # 1. 客流时段建议
    time_period = dist_data['time_period']
    peak_hours = time_period.head(3).index.tolist()
    recommendations.append(f"【客流高峰时段】{', '.join(peak_hours)}为客流高峰，建议增设引导人员")
    
    # 2. 景点热度建议
    attractions = dist_data['attractions']
    top_attraction = attractions.index[0]
    recommendations.append(f"【热门景点】{top_attraction}打卡人数最多，建议增设休息设施和拍照点")
    
    # 3. 节假日运营建议
    holiday_comp = trend_data['holiday_comparison']
    if '节假日' in holiday_comp.index:
        holiday_flow = holiday_comp.loc['节假日', '客流量']
        workday_flow = holiday_comp.loc['工作日', '客流量']
        if holiday_flow > workday_flow * 1.5:
            recommendations.append(f"【节假日策略】节假日客流是工作日的{holiday_flow/workday_flow:.1f}倍，建议提前制定分流预案")
    
    # 4. 消费建议
    by_province = cons_data['by_province']
    top_province = by_province.index[0]
    top_consumption = by_province.loc[top_province, '人均消费']
    recommendations.append(f"【消费引导】{top_province}游客人均消费最高({top_consumption:.0f}元)，可针对性推送文创产品")
    
    # 5. 体验优化建议
    high_sat = exp_data['high_satisfaction']
    low_sat = exp_data['low_satisfaction']
    if high_sat['avg_spots'] > low_sat['avg_spots'] + 0.5:
        recommendations.append(f"【体验优化】高满意度游客平均打卡{high_sat['avg_spots']:.1f}个景点，建议优化景点间动线")
    
    # 6. 年龄段分析
    by_age = cons_data['by_age']
    if len(by_age) > 0:
        top_age = by_age.index[0]
        recommendations.append(f"【目标客群】{top_age}消费能力较强，可针对该年龄段设计专属套餐")
    
    return recommendations


# ==================== 输出模块 ====================
def save_analysis_report(df, trend_data, dist_data, cons_data, exp_data, 
                         recommendations, output_dir):
    """保存分析报告"""
    report_path = os.path.join(output_dir, '分析报告.txt')
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("=" * 60 + "\n")
        f.write("        文旅景区客流分析报告\n")
        f.write("=" * 60 + "\n")
        f.write(f"分析日期: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"数据范围: {df['入园日期'].min().strftime('%Y-%m-%d')} 至 {df['入园日期'].max().strftime('%Y-%m-%d')}\n")
        f.write(f"有效样本: {len(df)} 条\n")
        f.write("-" * 60 + "\n\n")
        
        # 一、数据概览
        f.write("【一、数据概览】\n")
        f.write(f"  总游客数: {len(df)}\n")
        f.write(f"  日均客流: {len(df) / df['入园日期'].nunique():.1f} 人\n")
        f.write(f"  平均游玩时长: {df['游玩时长'].mean():.1f} 分钟\n")
        f.write(f"  平均消费金额: {df['消费金额'].mean():.1f} 元\n")
        f.write(f"  平均满意度: {df['满意度评分'].mean():.2f} 分\n")
        f.write(f"  涵盖省份: {df['来源省份'].nunique()} 个\n")
        f.write("\n")
        
        # 二、客流趋势
        f.write("【二、客流趋势分析】\n")
        holiday_comp = trend_data['holiday_comparison']
        for idx, row in holiday_comp.iterrows():
            f.write(f"  {idx}: 客流量 {int(row['客流量'])} 人, 人均消费 {row['人均消费']:.1f} 元, 满意度 {row['满意度']:.2f}\n")
        
        monthly = trend_data['monthly']
        f.write(f"\n  月度客流:\n")
        for month, count in monthly.items():
            f.write(f"    {month}: {count} 人\n")
        f.write("\n")
        
        # 三、客流分布
        f.write("【三、客流分布分析】\n")
        f.write("  入园时段分布:\n")
        for period, count in dist_data['time_period'].items():
            pct = count / len(df) * 100
            f.write(f"    {period}: {count} 人 ({pct:.1f}%)\n")
        
        f.write("\n  景点热度排行:\n")
        for i, (spot, count) in enumerate(dist_data['attractions'].head(8).items(), 1):
            f.write(f"    {i}. {spot}: {count} 次\n")
        
        f.write("\n  游客来源省份TOP10:\n")
        for i, (prov, count) in enumerate(dist_data['provinces'].items(), 1):
            pct = count / len(df) * 100
            f.write(f"    {i}. {prov}: {count} 人 ({pct:.1f}%)\n")
        f.write("\n")
        
        # 四、消费分析
        f.write("【四、消费分析】\n")
        f.write("  不同年龄段消费:\n")
        for age, row in cons_data['by_age'].iterrows():
            f.write(f"    {age}: 人均消费 {row['人均消费']:.1f} 元, 人数 {int(row['人数'])}\n")
        
        f.write(f"\n  消费与游玩时长相关性: {cons_data['correlation']:.3f}\n")
        
        f.write("\n  省份消费排行TOP5:\n")
        for i, (prov, row) in enumerate(cons_data['by_province'].head(5).iterrows(), 1):
            f.write(f"    {i}. {prov}: 人均消费 {row['人均消费']:.1f} 元\n")
        f.write("\n")
        
        # 五、体验分析
        f.write("【五、体验分析】\n")
        f.write("  满意度分布:\n")
        for score, count in exp_data['distribution'].items():
            pct = count / len(df) * 100
            f.write(f"    {score}分: {count} 人 ({pct:.1f}%)\n")
        
        f.write(f"\n  平均满意度: {exp_data['stats']['mean']:.2f} 分\n")
        f.write(f"  高满意度(4-5分)占比: {(df['满意度评分'] >= 4).sum() / len(df) * 100:.1f}%\n")
        
        f.write("\n  高满意度游客特征:\n")
        f.write(f"    平均游玩时长: {exp_data['high_satisfaction']['avg_duration']:.1f} 分钟\n")
        f.write(f"    平均消费金额: {exp_data['high_satisfaction']['avg_consumption']:.1f} 元\n")
        f.write(f"    平均打卡景点: {exp_data['high_satisfaction']['avg_spots']:.1f} 个\n")
        f.write("\n")
        
        # 六、运营建议
        f.write("【六、运营建议】\n")
        for i, rec in enumerate(recommendations, 1):
            f.write(f"  {i}. {rec}\n")
        
        f.write("\n" + "=" * 60 + "\n")
        f.write("报告生成完成\n")
    
    print(f"  ✓ 已保存：分析报告.txt")
    return report_path


def save_high_value_tourists(df, output_dir):
    """保存高价值游客数据"""
    high_value = df[
        (df['满意度评分'] >= 4) & 
        (df['消费金额'] >= df['消费金额'].quantile(0.75)) &
        (df['打卡景点数'] >= 3)
    ].copy()
    
    high_value['打卡景点'] = high_value['打卡景点列表'].apply(lambda x: '|'.join(x))
    high_value = high_value.drop(columns=['打卡景点列表', '周几', '是否节假日', '打卡景点数'], errors='ignore')
    
    output_path = os.path.join(output_dir, '高价值游客数据.xlsx')
    high_value.to_excel(output_path, index=False, engine='openpyxl')
    
    print(f"  ✓ 已保存：高价值游客数据.xlsx ({len(high_value)} 条)")
    return output_path


# ==================== 主函数 ====================
def main():
    """主函数"""
    print("=" * 60)
    print("    文旅景区客流分析系统")
    print("=" * 60)
    
    # 创建输出目录
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"\n输出目录: {OUTPUT_DIR}")
    
    # 1. 加载数据
    df = load_data(DATA_FILE)
    
    # 2. 数据处理
    df = process_data(df)
    
    # 3. 数据分析
    trend_data = analyze_trend(df)
    dist_data = analyze_distribution(df)
    cons_data = analyze_consumption(df)
    exp_data = analyze_experience(df)
    
    # 4. 生成可视化图表
    generate_all_charts(df, OUTPUT_DIR)
    
    # 5. 生成运营建议
    recommendations = generate_recommendations(df, trend_data, dist_data, cons_data, exp_data)
    
    # 6. 保存分析报告
    save_analysis_report(df, trend_data, dist_data, cons_data, exp_data, 
                         recommendations, OUTPUT_DIR)
    
    # 7. 保存高价值游客数据
    save_high_value_tourists(df, OUTPUT_DIR)
    
    print("\n" + "=" * 60)
    print("    分析完成！")
    print("=" * 60)
    print(f"\n输出文件位置: {os.path.abspath(OUTPUT_DIR)}")
    print("\n生成的文件:")
    print("  - 客流趋势图.png")
    print("  - 景点热度图.png")
    print("  - 游客来源分布图.png")
    print("  - 消费游玩时长关系图.png")
    print("  - 满意度分布图.png")
    print("  - 分析报告.txt")
    print("  - 高价值游客数据.xlsx")
    
    print("\n运营建议摘要:")
    for i, rec in enumerate(recommendations, 1):
        print(f"  {i}. {rec}")


if __name__ == "__main__":
    main()
