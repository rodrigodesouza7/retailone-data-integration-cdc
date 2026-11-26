-- RetailOne: controlled transactional operations (initial implementation).
CREATE FUNCTION retail.stock_key(p_store uuid, p_product uuid) RETURNS bigint
LANGUAGE sql IMMUTABLE STRICT SET search_path = pg_catalog AS $$
 SELECT hashtextextended(p_store::text || ':' || p_product::text, 0);
$$;
CREATE FUNCTION retail.stock_entry(p_id uuid,p_store uuid,p_product uuid,p_delta integer,p_type text,p_at timestamptz) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE m retail.inventory_movements%ROWTYPE; balance bigint;
BEGIN
 IF p_type NOT IN ('RECEIPT','ADJUSTMENT') OR p_delta IS NULL OR p_delta = 0 OR (p_type='RECEIPT' AND p_delta<0) THEN RAISE EXCEPTION 'Invalid stock entry'; END IF;
 PERFORM pg_advisory_xact_lock(retail.stock_key(p_store,p_product));
 SELECT * INTO m FROM retail.inventory_movements WHERE movement_id=p_id;
 IF FOUND THEN
  IF ROW(m.store_id,m.product_id,m.quantity_delta,m.type,m.occurred_at) IS DISTINCT FROM ROW(p_store,p_product,p_delta,p_type,p_at) THEN RAISE EXCEPTION 'Divergent movement retry'; END IF;
  RETURN;
 END IF;
 SELECT coalesce(sum(quantity_delta),0) INTO balance FROM retail.inventory_movements WHERE store_id=p_store AND product_id=p_product;
 IF balance+p_delta<0 THEN RAISE EXCEPTION 'Insufficient stock'; END IF;
 INSERT INTO retail.inventory_movements(movement_id,store_id,product_id,quantity_delta,type,occurred_at) VALUES(p_id,p_store,p_product,p_delta,p_type,p_at);
END;
$$;
CREATE FUNCTION retail.complete_sale(p_sale uuid,p_at timestamptz) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE s retail.sales%ROWTYPE; k bigint; r record;
BEGIN
 SELECT * INTO STRICT s FROM retail.sales WHERE sale_id=p_sale FOR UPDATE;
 IF s.completed_at=p_at THEN RETURN; END IF;
 IF s.status<>'PENDING' OR p_at IS NULL OR p_at<s.updated_at THEN RAISE EXCEPTION 'Invalid sale transition'; END IF;
 IF NOT EXISTS(SELECT 1 FROM retail.stores WHERE store_id=s.store_id AND is_active AND (channel='PHYSICAL' OR s.customer_id IS NOT NULL)) OR (s.customer_id IS NOT NULL AND NOT EXISTS(SELECT 1 FROM retail.customers WHERE customer_id=s.customer_id AND is_active)) THEN RAISE EXCEPTION 'Invalid store or customer'; END IF;
 IF NOT EXISTS(SELECT 1 FROM retail.sale_items WHERE sale_id=p_sale) OR EXISTS(SELECT 1 FROM retail.sale_items i JOIN retail.products p USING(product_id) WHERE i.sale_id=p_sale AND NOT p.is_active) THEN RAISE EXCEPTION 'Invalid sale items'; END IF;
 FOR k IN SELECT DISTINCT retail.stock_key(s.store_id,product_id) FROM retail.sale_items WHERE sale_id=p_sale ORDER BY 1 LOOP
  PERFORM pg_advisory_xact_lock(k);
 END LOOP;
 FOR r IN SELECT product_id,sum(quantity) AS demand FROM retail.sale_items WHERE sale_id=p_sale GROUP BY product_id LOOP
  IF (SELECT coalesce(sum(quantity_delta),0) FROM retail.inventory_movements WHERE store_id=s.store_id AND product_id=r.product_id)<r.demand THEN RAISE EXCEPTION 'Insufficient stock'; END IF;
 END LOOP;
 INSERT INTO retail.inventory_movements(movement_id,store_id,product_id,quantity_delta,type,occurred_at,sale_item_id)
 SELECT gen_random_uuid(),s.store_id,product_id,-quantity,'SALE',p_at,sale_item_id FROM retail.sale_items WHERE sale_id=p_sale;
 UPDATE retail.sales SET status='COMPLETED',completed_at=p_at,updated_at=p_at WHERE sale_id=p_sale;
END;
$$;
CREATE FUNCTION retail.cancel_sale(p_sale uuid,p_at timestamptz) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE s retail.sales%ROWTYPE;
BEGIN
 SELECT * INTO STRICT s FROM retail.sales WHERE sale_id=p_sale FOR UPDATE;
 IF s.status='CANCELED' AND s.canceled_at=p_at THEN RETURN; END IF;
 IF s.status<>'PENDING' OR p_at IS NULL OR p_at<s.updated_at THEN RAISE EXCEPTION 'Invalid cancellation'; END IF;
 UPDATE retail.sales SET status='CANCELED',canceled_at=p_at,updated_at=p_at WHERE sale_id=p_sale;
END;
$$;
CREATE FUNCTION retail.resolve_payment(p_payment uuid,p_status text,p_at timestamptz) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE p retail.payments%ROWTYPE; s retail.sales%ROWTYPE;
BEGIN
 SELECT * INTO STRICT s FROM retail.sales WHERE sale_id=(SELECT sale_id FROM retail.payments WHERE payment_id=p_payment) FOR UPDATE;
 SELECT * INTO STRICT p FROM retail.payments WHERE payment_id=p_payment FOR UPDATE;
 IF p.status=p_status AND p.updated_at=p_at THEN RETURN; END IF;
 IF p.status<>'PENDING' OR p_status NOT IN ('APPROVED','FAILED') OR p_at IS NULL OR p_at<p.updated_at OR (s.status='CANCELED' AND p_status='APPROVED') THEN RAISE EXCEPTION 'Invalid payment transition'; END IF;
 UPDATE retail.payments SET status=p_status,approved_at=CASE WHEN p_status='APPROVED' THEN p_at END,updated_at=p_at WHERE payment_id=p_payment;
END;
$$;
REVOKE ALL ON ALL TABLES IN SCHEMA retail FROM PUBLIC, oltp_app, oltp_cdc, oltp_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA retail TO oltp_app, oltp_cdc, oltp_readonly;
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA retail FROM PUBLIC;
GRANT EXECUTE ON FUNCTION retail.stock_entry(uuid,uuid,uuid,integer,text,timestamptz), retail.complete_sale(uuid,timestamptz), retail.cancel_sale(uuid,timestamptz), retail.resolve_payment(uuid,text,timestamptz) TO oltp_app;

-- Controlled catalog inserts: identical retries are accepted.
CREATE FUNCTION retail.create_store(p_id uuid,p_name text,p_channel text) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 INSERT INTO retail.stores(store_id,name,channel) VALUES(p_id,p_name,p_channel) ON CONFLICT(store_id) DO NOTHING;
 IF NOT EXISTS(SELECT 1 FROM retail.stores WHERE store_id=p_id AND name=p_name AND channel=p_channel) THEN RAISE EXCEPTION 'Divergent store retry'; END IF;
END; $$;
CREATE FUNCTION retail.create_product(p_id uuid,p_sku text,p_name text,p_category text,p_price numeric,p_at timestamptz) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 INSERT INTO retail.products(product_id,sku,name,category,current_price,updated_at) VALUES(p_id,p_sku,p_name,p_category,p_price,p_at) ON CONFLICT(product_id) DO NOTHING;
 IF NOT EXISTS(SELECT 1 FROM retail.products WHERE product_id=p_id AND ROW(sku,name,category,current_price,updated_at)=ROW(p_sku,p_name,p_category,p_price,p_at)) THEN RAISE EXCEPTION 'Divergent product retry'; END IF;
END; $$;
CREATE FUNCTION retail.create_customer(p_id uuid,p_code text) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 INSERT INTO retail.customers(customer_id,customer_code) VALUES(p_id,p_code) ON CONFLICT(customer_id) DO NOTHING;
 IF NOT EXISTS(SELECT 1 FROM retail.customers WHERE customer_id=p_id AND customer_code=p_code) THEN RAISE EXCEPTION 'Divergent customer retry'; END IF;
END; $$;
CREATE FUNCTION retail.open_sale(p_id uuid,p_store uuid,p_customer uuid,p_at timestamptz) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM retail.stores WHERE store_id=p_store AND is_active AND (channel='PHYSICAL' OR p_customer IS NOT NULL)) OR (p_customer IS NOT NULL AND NOT EXISTS(SELECT 1 FROM retail.customers WHERE customer_id=p_customer AND is_active)) THEN RAISE EXCEPTION 'Invalid catalog'; END IF;
 INSERT INTO retail.sales(sale_id,store_id,customer_id,status,created_at,updated_at) VALUES(p_id,p_store,p_customer,'PENDING',p_at,p_at) ON CONFLICT(sale_id) DO NOTHING;
 IF NOT EXISTS(SELECT 1 FROM retail.sales WHERE sale_id=p_id AND ROW(store_id,customer_id,created_at) IS NOT DISTINCT FROM ROW(p_store,p_customer,p_at)) THEN RAISE EXCEPTION 'Divergent sale retry'; END IF;
END; $$;
CREATE FUNCTION retail.add_sale_item(p_id uuid,p_sale uuid,p_product uuid,p_qty integer,p_price numeric,p_discount numeric,p_tax numeric) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE s retail.sales%ROWTYPE; i retail.sale_items%ROWTYPE;
BEGIN
 SELECT * INTO STRICT s FROM retail.sales WHERE sale_id=p_sale FOR UPDATE;
 SELECT * INTO i FROM retail.sale_items WHERE sale_item_id=p_id;
 IF FOUND THEN
 IF ROW(i.sale_id,i.product_id,i.quantity,i.unit_price,i.discount_amount,i.tax_amount) IS DISTINCT FROM ROW(p_sale,p_product,p_qty,p_price,p_discount,p_tax) THEN RAISE EXCEPTION 'Divergent item retry'; END IF; RETURN; END IF;
 IF s.status<>'PENDING' OR NOT EXISTS(SELECT 1 FROM retail.products WHERE product_id=p_product AND is_active) THEN RAISE EXCEPTION 'Invalid sale item'; END IF;
 INSERT INTO retail.sale_items VALUES(p_id,p_sale,p_product,p_qty,p_price,p_discount,p_tax);
END; $$;
CREATE FUNCTION retail.open_payment(p_id uuid,p_sale uuid,p_amount numeric,p_method text,p_at timestamptz) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE s retail.sales%ROWTYPE; p retail.payments%ROWTYPE;
BEGIN
 SELECT * INTO STRICT s FROM retail.sales WHERE sale_id=p_sale FOR UPDATE;
 SELECT * INTO p FROM retail.payments WHERE payment_id=p_id;
 IF FOUND THEN IF ROW(p.sale_id,p.amount,p.method,p.created_at) IS DISTINCT FROM ROW(p_sale,p_amount,p_method,p_at) THEN RAISE EXCEPTION 'Divergent payment retry'; END IF; RETURN; END IF;
 IF s.status='CANCELED' OR p_at<s.created_at THEN RAISE EXCEPTION 'Invalid payment'; END IF;
 INSERT INTO retail.payments(payment_id,sale_id,amount,method,status,created_at,updated_at) VALUES(p_id,p_sale,p_amount,p_method,'PENDING',p_at,p_at);
END; $$;
-- Return payload: JSON array of {return_item_id,sale_item_id,quantity}.
CREATE FUNCTION retail.accept_return(p_id uuid,p_sale uuid,p_at timestamptz,p_items jsonb) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE s retail.sales%ROWTYPE; i retail.sale_items%ROWTYPE; r record; prev bigint; net numeric; existing jsonb; requested jsonb;
BEGIN
 SELECT * INTO STRICT s FROM retail.sales WHERE sale_id=p_sale FOR UPDATE;
 IF jsonb_typeof(p_items) IS DISTINCT FROM 'array' OR jsonb_array_length(p_items)=0 THEN RAISE EXCEPTION 'Empty return'; END IF;
 SELECT jsonb_agg(to_jsonb(x) ORDER BY x.return_item_id) INTO requested FROM jsonb_to_recordset(p_items) AS x(return_item_id uuid,sale_item_id uuid,quantity integer);
 IF EXISTS(SELECT 1 FROM retail.returns WHERE return_id=p_id) THEN
 SELECT jsonb_agg(jsonb_build_object('return_item_id',return_item_id,'sale_item_id',sale_item_id,'quantity',quantity) ORDER BY return_item_id) INTO existing FROM retail.return_items WHERE return_id=p_id;
 IF existing IS DISTINCT FROM requested OR NOT EXISTS(SELECT 1 FROM retail.returns WHERE return_id=p_id AND sale_id=p_sale AND occurred_at=p_at) THEN RAISE EXCEPTION 'Divergent return retry'; END IF; RETURN; END IF;
 IF s.status NOT IN ('COMPLETED','PARTIALLY_RETURNED') OR p_at IS NULL OR p_at<s.updated_at THEN RAISE EXCEPTION 'Invalid return'; END IF;
 INSERT INTO retail.returns VALUES(p_id,p_sale,p_at);
 FOR r IN SELECT * FROM jsonb_to_recordset(p_items) AS x(return_item_id uuid,sale_item_id uuid,quantity integer) ORDER BY sale_item_id LOOP
 SELECT * INTO STRICT i FROM retail.sale_items WHERE sale_item_id=r.sale_item_id AND sale_id=p_sale FOR UPDATE;
 SELECT coalesce(sum(quantity),0) INTO prev FROM retail.return_items WHERE sale_item_id=i.sale_item_id;
 IF r.quantity IS NULL OR r.quantity<=0 OR prev+r.quantity>i.quantity THEN RAISE EXCEPTION 'Invalid return quantity'; END IF;
 net:=i.quantity*i.unit_price-i.discount_amount;
 INSERT INTO retail.return_items VALUES(r.return_item_id,p_id,i.sale_item_id,r.quantity,round(net*(prev+r.quantity)/i.quantity,2)-round(net*prev/i.quantity,2),round(i.tax_amount*(prev+r.quantity)/i.quantity,2)-round(i.tax_amount*prev/i.quantity,2));
 END LOOP;
 UPDATE retail.sales SET status=CASE WHEN EXISTS(SELECT 1 FROM retail.sale_items si WHERE si.sale_id=p_sale AND si.quantity>(SELECT coalesce(sum(ri.quantity),0) FROM retail.return_items ri WHERE ri.sale_item_id=si.sale_item_id)) THEN 'PARTIALLY_RETURNED' ELSE 'RETURNED' END,updated_at=p_at WHERE sale_id=p_sale;
END; $$;
CREATE FUNCTION retail.restock_return(p_id uuid,p_item uuid,p_qty integer,p_at timestamptz) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE s retail.sales%ROWTYPE; r retail.return_items%ROWTYPE; i retail.sale_items%ROWTYPE; m retail.inventory_movements%ROWTYPE;
BEGIN
 SELECT * INTO STRICT s FROM retail.sales WHERE sale_id=(SELECT t.sale_id FROM retail.returns t JOIN retail.return_items ri USING(return_id) WHERE ri.return_item_id=p_item) FOR UPDATE;
 SELECT * INTO STRICT r FROM retail.return_items WHERE return_item_id=p_item FOR UPDATE;
 SELECT * INTO STRICT i FROM retail.sale_items WHERE sale_item_id=r.sale_item_id AND sale_id=s.sale_id;
 PERFORM pg_advisory_xact_lock(retail.stock_key(s.store_id,i.product_id));
 SELECT * INTO m FROM retail.inventory_movements WHERE movement_id=p_id;
 IF FOUND THEN IF ROW(m.return_item_id,m.quantity_delta,m.occurred_at,m.type) IS DISTINCT FROM ROW(p_item,p_qty,p_at,'RETURN'::text) THEN RAISE EXCEPTION 'Divergent restock retry'; END IF; RETURN; END IF;
 IF p_qty IS NULL OR p_qty<=0 OR p_at IS NULL OR p_at<(SELECT occurred_at FROM retail.returns WHERE return_id=r.return_id) OR p_qty+(SELECT coalesce(sum(quantity_delta),0) FROM retail.inventory_movements WHERE return_item_id=p_item)>r.quantity THEN RAISE EXCEPTION 'Invalid restock'; END IF;
 INSERT INTO retail.inventory_movements(movement_id,store_id,product_id,quantity_delta,type,occurred_at,return_item_id) VALUES(p_id,s.store_id,i.product_id,p_qty,'RETURN',p_at,p_item);
END; $$;
CREATE FUNCTION retail.open_refund(p_id uuid,p_payment uuid,p_amount numeric,p_at timestamptz) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE p retail.payments%ROWTYPE; r retail.refunds%ROWTYPE;
BEGIN
 PERFORM 1 FROM retail.sales WHERE sale_id=(SELECT sale_id FROM retail.payments WHERE payment_id=p_payment) FOR UPDATE;
 SELECT * INTO STRICT p FROM retail.payments WHERE payment_id=p_payment FOR UPDATE;
 SELECT * INTO r FROM retail.refunds WHERE refund_id=p_id;
 IF FOUND THEN IF ROW(r.payment_id,r.amount,r.created_at) IS DISTINCT FROM ROW(p_payment,p_amount,p_at) THEN RAISE EXCEPTION 'Divergent refund retry'; END IF; RETURN; END IF;
 IF p.approved_at IS NULL OR p_at<p.approved_at OR p_amount IS NULL OR p_amount<=0 OR p_amount+(SELECT coalesce(sum(amount),0) FROM retail.refunds WHERE payment_id=p_payment AND status IN ('PENDING','COMPLETED'))>p.amount THEN RAISE EXCEPTION 'Invalid refund'; END IF;
 INSERT INTO retail.refunds(refund_id,payment_id,amount,status,created_at) VALUES(p_id,p_payment,p_amount,'PENDING',p_at);
END; $$;
CREATE FUNCTION retail.resolve_refund(p_id uuid,p_status text,p_at timestamptz) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE p retail.payments%ROWTYPE; r retail.refunds%ROWTYPE; total numeric;
BEGIN
 PERFORM 1 FROM retail.sales WHERE sale_id=(SELECT p2.sale_id FROM retail.payments p2 JOIN retail.refunds r2 USING(payment_id) WHERE r2.refund_id=p_id) FOR UPDATE;
 SELECT * INTO STRICT p FROM retail.payments WHERE payment_id=(SELECT payment_id FROM retail.refunds WHERE refund_id=p_id) FOR UPDATE;
 SELECT * INTO STRICT r FROM retail.refunds WHERE refund_id=p_id FOR UPDATE;
 IF r.status=p_status AND r.resolved_at=p_at THEN RETURN; END IF;
 IF r.status<>'PENDING' OR p_status IS NULL OR p_status NOT IN ('COMPLETED','FAILED') OR p_at IS NULL OR p_at<r.created_at THEN RAISE EXCEPTION 'Invalid refund transition'; END IF;
 UPDATE retail.refunds SET status=p_status,resolved_at=p_at WHERE refund_id=p_id;
 SELECT coalesce(sum(amount),0) INTO total FROM retail.refunds WHERE payment_id=p.payment_id AND status='COMPLETED';
 UPDATE retail.payments SET status=CASE WHEN total=p.amount THEN 'REFUNDED' WHEN total>0 THEN 'PARTIALLY_REFUNDED' ELSE 'APPROVED' END,updated_at=greatest(updated_at,p_at) WHERE payment_id=p.payment_id;
END; $$;
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA retail FROM PUBLIC;
GRANT EXECUTE ON FUNCTION retail.create_store(uuid,text,text),retail.create_product(uuid,text,text,text,numeric,timestamptz),retail.create_customer(uuid,text),retail.open_sale(uuid,uuid,uuid,timestamptz),retail.add_sale_item(uuid,uuid,uuid,integer,numeric,numeric,numeric),retail.open_payment(uuid,uuid,numeric,text,timestamptz),retail.accept_return(uuid,uuid,timestamptz,jsonb),retail.restock_return(uuid,uuid,integer,timestamptz),retail.open_refund(uuid,uuid,numeric,timestamptz),retail.resolve_refund(uuid,text,timestamptz) TO oltp_app;
