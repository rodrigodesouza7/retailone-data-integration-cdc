"""Read-only portfolio dashboard. Operational evidence is historical."""
import json
from uuid import UUID
from decimal import Decimal
import sys
from pathlib import Path
import pandas as pd
import streamlit as st
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from retail_data.common.database import connect

st.set_page_config(page_title='RetailOne Analytics', layout='wide')
st.markdown("""<style>
[data-testid="stMetric"] {background: #182b42; border: 1px solid #344a63; padding: 16px; border-radius: 10px;}
[data-testid="stMetricValue"] {font-size: 1.65rem;}
.block-container {padding-top: 2.5rem; padding-bottom: 2rem;}
</style>""", unsafe_allow_html=True)
st.title('RetailOne Analytics')
st.caption('Dados sintéticos • PostgreSQL Gold • calendário UTC')
STATE = ROOT/'.retailone-runtime'

def read_audit():
    try:
        return json.loads((STATE/'audit.json').read_text())
    except (OSError, ValueError):
        return {}

def query(db, sql):
    cur = db.execute(sql)
    rows = [tuple(str(v) if isinstance(v, UUID) else v for v in row) for row in cur.fetchall()]
    return pd.DataFrame(rows, columns=[c.name for c in cur.description])

def money(v):
    return f'R$ {v:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.')

def metrics(items):
    for col, (label, value) in zip(st.columns(len(items)), items):
        col.metric(label, value)

LABELS = {
    'sale_date':'Data da venda','payment_date':'Data do pagamento','movement_date':'Data do movimento',
    'store_name':'Loja','product_name':'Produto','category':'Categoria','sale_count':'Vendas',
    'completed_count':'Concluídas','canceled_count':'Canceladas','returned_count':'Com devolução',
    'gross_revenue':'Receita bruta','net_revenue':'Receita líquida','gross_receipts':'Recebimentos brutos',
    'net_receipts':'Recebimentos líquidos','refunded_amount':'Reembolsos','balance':'Saldo (un.)',
    'sold_quantity':'Quantidade vendida','returned_quantity':'Quantidade devolvida','quantity_delta':'Movimento (un.)',
    'method':'Meio de pagamento','status':'Estado','amount':'Valor','entity':'Entidade',
    'valid_from':'Vigência inicial','valid_to':'Vigência final','current':'Versão aberta','attributes':'Atributos',
    'topic':'Tópico','partition':'Partição','checkpoint':'Checkpoint','low':'Offset inicial','high':'Offset final',
    'offset_distance':'Distância de offsets','within_retention':'Dentro da retenção','name':'Nome',
    'active':'Ativo','retained_bytes':'WAL retido (bytes)','observed_at':'Observado em UTC','elapsed':'Duração (s)',
    'stage':'Etapa','created_at':'Criação','approved_at':'Aprovação','occurred_at':'Ocorrência','movement_type':'Tipo de movimento',
}
MONEY = {'gross_revenue','net_revenue','gross_receipts','net_receipts','refunded_amount','amount','discount_amount','tax_amount'}

def table(data, key):
    export = data.copy()
    # Keep full identifiers in CSV, but prioritize business fields in the UI.
    technical = [c for c in data if c.endswith('_id') or c.endswith('_epoch') or c.endswith('_lsn')]
    visible = [c for c in data if c not in technical]
    priority = ['sale_date','payment_date','movement_date','store_name','product_name','category','entity','valid_from','valid_to','current']
    visible = [c for c in priority if c in visible] + [c for c in visible if c not in priority]
    view = data[visible].copy()
    for c in view:
        if c in MONEY:
            view[c] = view[c].map(lambda v: money(v) if pd.notna(v) else '')
        elif view[c].dtype == object:
            view[c] = view[c].map(lambda v: str(v) if isinstance(v, (UUID, Decimal)) else v)
    st.dataframe(view.rename(columns=LABELS), hide_index=True, use_container_width=True)
    if technical:
        with st.expander('Identificadores técnicos'):
            st.dataframe(data[technical].astype('string'), hide_index=True, use_container_width=True)
    st.download_button('Exportar CSV completo', export.to_csv(index=False).encode('utf-8-sig'), f'{key}.csv', 'text/csv', key=key)

def filters(data, date=None):
    if data.empty:
        st.info('Sem registros disponíveis.'); st.stop()
    if 'store_name' in data:
        options = sorted(data.store_name.unique())
        selected = st.sidebar.multiselect('Lojas', options, default=options)
        data = data[data.store_name.isin(selected)]
    if date and not data.empty:
        bounds = st.sidebar.date_input('Período UTC', (data[date].min(), data[date].max()))
        if len(bounds) != 2: st.stop()
        data = data[data[date].between(*bounds)]
    return data

def chart(data, index, columns):
    if not data.empty:
        st.line_chart(data.groupby(index)[columns].sum().astype(float).rename(columns=LABELS))

def monitoring(audit):
    st.subheader('Evidência operacional da última execução')
    if not audit:
        st.info('Nenhuma auditoria disponível.'); return
    st.write('Estado:', audit.get('status'), ' | UTC:', audit.get('observed_at'))
    if audit.get('status') != 'PASS':
        st.warning('Execução não aprovada; métricas completas indisponíveis.')
    evidence = audit.get('evidence', {})
    obs = audit.get('metrics', {})
    topics = pd.DataFrame(obs.get('topics', []))
    if not topics.empty:
        metrics([('Tópicos', len(topics)), ('Distância total de offsets', int(topics.offset_distance.sum())), ('Dentro da retenção', int(topics.within_retention.sum())), ('Erros Bronze', evidence.get('errors', '—'))])
        table(topics, 'kafka_offsets')
    delays = obs.get('observed_ingestion_delay_p50_p95_seconds', [])
    if len(delays) == 2:
        metrics([('Atraso observado p50', f'{delays[0]:.2f} s'), ('Atraso observado p95', f'{delays[1]:.2f} s')])
    st.caption('Atraso histórico de ingestão, não latência ponta a ponta. Distância checkpoint/high não equivale à confirmação do consumer group.')
    slots = pd.DataFrame(obs.get('wal_slots', []))
    if not slots.empty: table(slots, 'wal_slots')
    bronze = evidence.get('bronze', {})
    st.subheader('Qualidade e volume de dados')
    metrics([('Eventos válidos', bronze.get('valid','—')), ('Tombstones',bronze.get('tombstone','—')), ('Registros Silver',evidence.get('silver_total','—')), ('Tabelas Gold',evidence.get('gold_readable','—'))])
    if evidence.get('silver'):
        st.bar_chart(pd.Series(evidence['silver'],name='Registros').sort_values(ascending=False))
    with st.expander('Evidência técnica JSON'):
        st.json(evidence)
    runs = []
    try:
        with (STATE/'runs.jsonl').open() as file:
            for line in file:
                try: runs.append(json.loads(line))
                except ValueError: continue
    except OSError: pass
    if runs:
        history = pd.DataFrame([{k:r.get(k) for k in ('observed_at','run_id','status','elapsed','stage')} for r in runs])
        st.subheader('Histórico de execuções'); table(history, 'pipeline_runs')
    durations = audit.get('durations', {})
    if durations:
        st.subheader('Duração por etapa (s)'); st.bar_chart(pd.Series(durations, name='seconds'))

audit = read_audit()
if audit.get('status') != 'PASS':
    st.warning('Sem auditoria recente aprovada; a Gold pode estar incompleta.')
else:
    st.caption('Última auditoria aprovada: '+str(audit.get('observed_at')))
if st.sidebar.button('Atualizar consultas'): st.rerun()
page = st.sidebar.radio('Página', ['Executive Overview','Sales Analytics','Financial Analytics','Inventory Analytics','Dimension History','Data Platform Monitoring'])
st.sidebar.caption('RetailOne • Ambiente demonstrativo local')
st.header(page)
if page == 'Data Platform Monitoring':
    monitoring(audit); st.stop()
try:
    with connect('analytics','readonly') as db:
        db.rollback()
        db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        if page in ('Executive Overview','Sales Analytics'):
            data = filters(query(db, 'SELECT m.*, s.name AS store_name FROM gold.mart_sales_daily m JOIN gold.dim_stores s USING(store_id)'), 'sale_date')
            gross, net = data.gross_revenue.sum(), data.net_revenue.sum()
            completed, count = int(data.completed_count.sum()), int(data.sale_count.sum())
            metrics([('Receita bruta',money(gross)),('Receita líquida',money(net)),('Vendas registradas',count),('Ticket líquido',money(net/completed) if completed else '—')])
            metrics([('Vendas concluídas',completed),('Cancelamento',f'{data.canceled_count.sum()/count:.1%}' if count else '—'),('Vendas com devolução',f'{data.returned_count.sum()/completed:.1%}' if completed else '—')])
            st.caption('Receita líquida após descontos e devoluções; tributos separados. Ticket por venda concluída, inclusive posteriormente devolvida.')
            st.subheader('Evolução diária da receita')
            chart(data,'sale_date',['gross_revenue','net_revenue'])
            table(data,'daily_sales')
            if page == 'Sales Analytics':
                products = query(db,'SELECT m.*, p.name AS product_name,s.name AS store_name FROM gold.mart_product_sales m JOIN gold.dim_products p USING(product_id) JOIN gold.dim_stores s USING(store_id)')
                keys = data[['store_id','sale_date']].drop_duplicates()
                products = products.merge(keys,on=['store_id','sale_date'])
                categories = sorted(products.category.unique())
                chosen = st.multiselect('Categorias (análise de produtos)',categories,default=categories)
                products = products[products.category.isin(chosen)]
                st.subheader('Receita líquida por produto')
                if not products.empty: st.bar_chart(products.groupby('product_name').net_revenue.sum().astype(float))
                table(products,'product_sales')
        elif page == 'Financial Analytics':
            data = query(db,"SELECT p.*, s.name AS store_name, (p.created_at AT TIME ZONE 'UTC')::date AS payment_date FROM gold.fct_payments p JOIN gold.dim_stores s USING(store_id)")
            data = filters(data,'payment_date')
            methods = sorted(data.method.unique())
            chosen = st.multiselect('Meios de pagamento',methods,default=methods)
            data = data[data.method.isin(chosen)]
            metrics([(label,money(data[key].sum())) for key,label in [('gross_receipts','Recebimentos brutos'),('refunded_amount','Estornos concluídos'),('net_receipts','Recebimentos líquidos')]])
            st.caption('Coorte pela criação do pagamento UTC; estornos acumulados atribuídos ao pagamento original. Não representa fluxo de caixa por data de liquidação.')
            st.subheader('Evolução dos recebimentos')
            chart(data,'payment_date',['gross_receipts','net_receipts'])
            table(data,'payments')
        elif page == 'Inventory Analytics':
            data = filters(query(db,'SELECT m.*, s.name AS store_name,p.name AS product_name,p.category FROM gold.mart_inventory m JOIN gold.dim_stores s USING(store_id) JOIN gold.dim_products p USING(product_id)'))
            categories = sorted(data.category.unique())
            chosen = st.multiselect('Categorias',categories,default=categories)
            data = data[data.category.isin(chosen)]
            st.subheader('Posição de estoque')
            st.metric('Saldo atual (unidades)',int(data.balance.sum()))
            st.caption('Saldo acumulado de todas as datas; não é estoque histórico na data selecionada.')
            if not data.empty: st.bar_chart(data.groupby('product_name').balance.sum())
            table(data,'inventory_balance')
            movements = query(db,"SELECT m.*, s.name AS store_name, p.name AS product_name, (m.occurred_at AT TIME ZONE 'UTC')::date AS movement_date FROM gold.fct_inventory_movements m JOIN gold.dim_stores s USING(store_id) JOIN gold.dim_products p USING(product_id)")
            movements = movements.merge(data[['store_id','product_id']].drop_duplicates(),on=['store_id','product_id'])
            if not movements.empty:
                bounds = st.date_input('Período das movimentações UTC',(movements.movement_date.min(),movements.movement_date.max()))
                if len(bounds)==2: movements = movements[movements.movement_date.between(*bounds)]
                else: st.stop()
                chart(movements,'movement_date',['quantity_delta'])
            table(movements,'inventory_movements')
        else:
            data = query(db,'SELECT * FROM gold.dim_history ORDER BY entity,entity_id,valid_from')
            entities = sorted(data.entity.unique())
            selected = st.multiselect('Entidades',entities,default=entities)
            data = data[data.entity.isin(selected)].copy()
            data['current'] = data.valid_to.isna()
            metrics([('Versões',len(data)),('Versões abertas',int(data.current.sum())),('Versões encerradas',int((~data.current).sum()))])
            st.caption('Vigência observada pelo CDC, não histórico anterior ao snapshot. Versão aberta não equivale necessariamente a cadastro comercial ativo.')
            if st.checkbox('Somente versões abertas'): data = data[data.current]
            if not data.empty:
                st.bar_chart(data.groupby('entity').size().rename('Versões'))
            data['attributes'] = data.attributes.map(lambda v: json.dumps(v,ensure_ascii=False,default=str))
            table(data,'dimension_history')
except Exception:
    st.error('Consulta indisponível. Verifique PostgreSQL Analytics e configuração local. Nenhuma credencial é exibida.')
    st.stop()
