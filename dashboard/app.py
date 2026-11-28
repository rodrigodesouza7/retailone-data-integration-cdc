"""Read-only analytics of the actual Gold tables, not a fixture."""
import json
import sys
from pathlib import Path
import pandas as pd
import streamlit as st
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from retail_data.common.database import connect
st.set_page_config(page_title='RetailOne Analytics',layout='wide')
st.title('RetailOne | Analytics & Monitoring')
st.caption('Dados sintéticos • PostgreSQL Gold • datas UTC')
state = ROOT/'.retailone-runtime/audit.json'
try:
    audit = json.loads(state.read_text())
except (OSError, ValueError):
    audit = None
if audit and audit['status'] != 'PASS':
    st.warning('Última execução registrada: '+audit['status']+' — resultados podem estar incompletos.')
if st.sidebar.button('Atualizar consultas'):
    st.rerun()
page = st.sidebar.radio('Página',['Visão executiva','Vendas','Financeiro','Estoque','Pipeline e qualidade'])

def query(db, sql):
    cur = db.execute(sql)
    return pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])

def money(v):
    return f'R$ {v:,.2f}'.replace(',','_').replace('.',',').replace('_','.')

try:
    with connect('analytics','readonly') as db:
        db.rollback()
        db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        if page in ('Visão executiva','Vendas'):
            sales = query(db,'SELECT m.*, s.name AS store_name FROM gold.mart_sales_daily m JOIN gold.dim_stores s USING(store_id) ORDER BY sale_date,store_name')
            if sales.empty:
                st.info('Sem vendas disponíveis.'); st.stop()
            stores = st.sidebar.multiselect('Lojas',sorted(sales.store_name.unique()),default=sorted(sales.store_name.unique()))
            dates = st.sidebar.date_input('Período UTC',(sales.sale_date.min(),sales.sale_date.max()))
            if len(dates)!=2: st.stop()
            sales = sales[sales.store_name.isin(stores)&sales.sale_date.between(*dates)]
            gross,net = sales.gross_revenue.sum(),sales.net_revenue.sum()
            completed = int(sales.completed_count.sum())
            for col,(label,value) in zip(st.columns(4),[('Receita bruta',money(gross)),('Receita líquida',money(net)),('Vendas concluídas',completed),('Ticket líquido',money(net/completed) if completed else '—')]): col.metric(label,value)
            st.caption('Receita líquida desconta descontos comerciais e devoluções; tributos registrados separadamente. Ticket = receita líquida / vendas concluídas.')
            trend = sales.groupby('sale_date')[['gross_revenue','net_revenue']].sum().astype(float)
            st.bar_chart(trend)
            st.dataframe(sales.drop(columns=['store_id']),hide_index=True)
            if page=='Vendas':
                products=query(db,'SELECT m.*, p.name AS product_name,s.name AS store_name FROM gold.mart_product_sales m JOIN gold.dim_products p USING(product_id) JOIN gold.dim_stores s USING(store_id)')
                products=products[products.store_name.isin(stores)&products.sale_date.between(*dates)]
                st.subheader('Receita líquida por produto')
                st.bar_chart(products.groupby('product_name').net_revenue.sum().astype(float))
                st.dataframe(products.drop(columns=['product_id','store_id']),hide_index=True)
        elif page=='Financeiro':
            data=query(db,'SELECT * FROM gold.mart_payment_methods ORDER BY method')
            for col,key,label in zip(st.columns(3),['gross_receipts','refunded_amount','net_receipts'],['Recebimentos brutos','Estornos concluídos','Recebimentos líquidos']): col.metric(label,money(data[key].sum()))
            st.caption('Todos os períodos; fluxo financeiro independente da receita comercial.')
            st.bar_chart(data.set_index('method')[['gross_receipts','net_receipts']].astype(float)); st.dataframe(data,hide_index=True)
        elif page=='Estoque':
            data=query(db,'SELECT s.name AS loja,p.name AS produto,m.balance FROM gold.mart_inventory m JOIN gold.dim_stores s USING(store_id) JOIN gold.dim_products p USING(product_id) ORDER BY loja,produto')
            st.metric('Saldo total em unidades',int(data.balance.sum())); st.bar_chart(data.groupby('produto').balance.sum().astype(float)); st.dataframe(data,hide_index=True)
        else:
            st.subheader('Última auditoria registrada pelo pipeline')
            if audit: st.json(audit)
            else: st.info('Nenhuma execução registrada. Dispare a DAG primeiro.')
            st.caption('Evidência histórica, não monitoramento em tempo real. Não mede lag Kafka nem latência ponta a ponta.')
except Exception:
    st.error('Consulta indisponível. Verifique o PostgreSQL Analytics e as configurações locais. Nenhuma credencial é exibida.')
    st.stop()
