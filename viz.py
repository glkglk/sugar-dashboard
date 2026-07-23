import pandas as pd
import plotly.express as px
import streamlit as st

# ================= 1. 页面全局配置 =================
st.set_page_config(page_title="海关食糖进出口交互看板", layout="wide", page_icon="📊")

st.title("📊 海关食糖进出口·多维可视化分析系统")
st.caption("💡 提示：侧边栏已升级为【多选模式】。留空代表全选；先选年份，下方的月份会自动精准联动！")


# ================= 2. 数据加载与缓存层 =================
@st.cache_data
def load_data():
    file_path = "master_sugar_data.csv"
    
    # 🛡️ 终极防弹读取机制：专治 WPS 保存后导致的编码突变和格式错位
    try:
        # 第一志愿：标准 UTF-8 读取
        df = pd.read_csv(file_path, encoding='utf-8-sig')
    except Exception:
        try:
            # 第二志愿：WPS 常用的 GBK 读取
            df = pd.read_csv(file_path, encoding='gbk')
        except Exception:
            # 终极保底：启用极度宽容的 python 引擎，并强行跳过被 WPS 搞坏的错乱行
            df = pd.read_csv(file_path, encoding='gb18030', engine='python', on_bad_lines='skip')
            
    # 🛡️ 智能兼容保险：兼容你手动改过的“数量”，以及未来可能又变成“第一数量”的情况
    if '第一数量' in df.columns:
        df = df.rename(columns={'第一数量': '数量'})
    if '第一计量单位' in df.columns:
        df = df.rename(columns={'第一计量单位': '计量单位'})
        
    df['数据年月'] = df['数据年月'].astype(str)
    # 自动截取前4位，生成一列“数据年份”，用于整年筛选
    df['数据年份'] = df['数据年月'].str[:4] 
    return df

df = load_data()


# ================= 3. 侧边栏：交互控制台 =================
st.sidebar.header("🎯 维度筛选控制台")

st.sidebar.markdown("**核心分析指标**")
target_col = st.sidebar.radio("图表分析维度：", ["人民币", "美元", "数量"])

st.sidebar.markdown("---")
st.sidebar.markdown("**数据过滤条件 (支持多选)**")

# 1. 流向筛选
selected_flow = st.sidebar.radio("1. 进出口流向", ["全部", "进口", "出口"])

# 2. 级联多选器：年份
year_opts = sorted(df['数据年份'].unique().tolist(), reverse=True)
selected_years = st.sidebar.multiselect("2. 筛选年份 (选整年，留空为全部)", year_opts)

# 3. 级联多选器：具体年月（根据年份智能联动）
if selected_years:
    month_opts = sorted(df[df['数据年份'].isin(selected_years)]['数据年月'].unique().tolist(), reverse=True)
else:
    month_opts = sorted(df['数据年月'].unique().tolist(), reverse=True)
selected_months = st.sidebar.multiselect("3. 筛选具体年月 (留空为全部)", month_opts)

# 4. 商品和国家多选器
goods_opts = df['商品名称'].dropna().unique().tolist()
selected_goods = st.sidebar.multiselect("4. 筛选商品类别 (可多选对比)", goods_opts)

country_opts = df['贸易伙伴名称'].dropna().unique().tolist()
selected_countries = st.sidebar.multiselect("5. 筛选国家/地区 (可多选对比)", country_opts)


# ================= 4. 数据核心多重过滤引擎 =================
filtered = df.copy()
# 剔除掉目标分析列为 0 的异常数据，避免干扰图表
if target_col in filtered.columns:
    filtered = filtered[filtered[target_col] > 0]

if selected_flow != "全部":
    filtered = filtered[filtered['流向'] == selected_flow]
    
# 多选框过滤逻辑：isin()
if selected_years:
    filtered = filtered[filtered['数据年份'].isin(selected_years)]
if selected_months:
    filtered = filtered[filtered['数据年月'].isin(selected_months)]
if selected_goods:
    filtered = filtered[filtered['商品名称'].isin(selected_goods)]
if selected_countries:
    filtered = filtered[filtered['贸易伙伴名称'].isin(selected_countries)]


# ================= 5. 主页面：KPI 指标卡片 =================
st.markdown("---")
k1, k2, k3, k4 = st.columns(4)
# 如果选的是数量，数值就没有小数点；如果是金额，保留两位小数
if target_col == "数量":
    k1.metric(f"当前筛选总【{target_col}】", f"{filtered[target_col].sum():,.0f} (千克)")
else:
    k1.metric(f"当前筛选总【{target_col}】", f"{filtered[target_col].sum():,.2f}")
    
k2.metric("匹配交易笔数", f"{len(filtered):,} 笔")
k3.metric("涉及商品种类", f"{filtered['商品名称'].nunique()} 种")
k4.metric("涉及国家/地区", f"{filtered['贸易伙伴名称'].nunique()} 个")
st.markdown("---")


# ================= 6. 主页面：动态图表渲染层 =================
if len(filtered) == 0:
    st.warning("⚠️ 哎呀！当前筛选组合下没有任何数据，请尝试在左侧取消一些过滤条件。")
else:
    col1, col2 = st.columns(2)

    with col1:
        st.subheader(f"📈 时间变化走势 ({target_col})")
        trend_df = filtered.groupby('数据年月')[target_col].sum().reset_index()
        trend_df['数据年月'] = trend_df['数据年月'].astype(str)
        
        fig_trend = px.line(trend_df, x='数据年月', y=target_col, markers=True)
        fig_trend.update_traces(line_color='#0068c9', line_width=3)
        fig_trend.update_xaxes(type='category', title="年月") 
        fig_trend.update_yaxes(title=target_col)
        st.plotly_chart(fig_trend, use_container_width=True)

    with col2:
        st.subheader(f"🌍 TOP 10 贸易国家榜单 ({target_col})")
        top_country = filtered.groupby('贸易伙伴名称')[target_col].sum().reset_index().nlargest(10, target_col).sort_values(target_col)
        fig_country = px.bar(top_country, x=target_col, y='贸易伙伴名称', orientation='h', color=target_col, color_continuous_scale='Blues')
        fig_country.update_layout(xaxis_title=target_col, yaxis_title="")
        st.plotly_chart(fig_country, use_container_width=True)

    col3, col4 = st.columns(2)

    with col3:
        st.subheader(f"🍬 商品结构占比 ({target_col})")
        good_pie = filtered.groupby('商品名称')[target_col].sum().reset_index()
        fig_pie = px.pie(good_pie, values=target_col, names='商品名称', hole=0.4)
        fig_pie.update_layout(legend=dict(orientation="h", yanchor="top", y=-0.1, xanchor="center", x=0.5))
        fig_pie.update_traces(textposition='inside', textinfo='percent')
        st.plotly_chart(fig_pie, use_container_width=True)

    with col4:
        st.subheader(f"🚢 贸易方式分布 ({target_col})")
        trade_bar = filtered.groupby('贸易方式名称')[target_col].sum().reset_index()
        fig_trade = px.bar(trade_bar, x='贸易方式名称', y=target_col, color='贸易方式名称')
        fig_trade.update_layout(xaxis_title="贸易方式", yaxis_title=target_col, showlegend=False)
        st.plotly_chart(fig_trade, use_container_width=True)


    # ================= 7. 主页面：数据审查与导出 =================
    with st.expander("🔍 点击展开：查看/导出当前筛选条件的底层明细数据"):
        st.dataframe(filtered, use_container_width=True)
        csv_data = filtered.to_csv(index=False, encoding='utf-8-sig')
        st.download_button(
            label="📥 一键导出当前明细至 Excel (CSV)",
            data=csv_data,
            file_name="海关糖类动态查询数据.csv",
            mime="text/csv"
        )