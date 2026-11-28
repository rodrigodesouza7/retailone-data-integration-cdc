from .records import record

def persist(conn, stream, topic, start, messages, *, source):
    from psycopg.types.json import Jsonb
    next_offset = start
    blocked = False
    with conn.transaction():
        conn.execute('INSERT INTO bronze.checkpoints VALUES (%s,%s,0,%s) ON CONFLICT DO NOTHING',(stream,topic,start))
        current = conn.execute('SELECT next_offset FROM bronze.checkpoints WHERE stream_epoch=%s AND topic=%s AND partition_id=0 FOR UPDATE',(stream,topic)).fetchone()[0]
        if current != start:
            raise RuntimeError('Concurrent checkpoint change')
        for msg in messages:
            if msg.topic()!=topic or msg.partition()!=0 or msg.offset()<next_offset:
                raise RuntimeError('Unexpected delivery order')
            key,value,headers,stamp,kind,digest,schema,status,error = record(msg)
            identity=(stream,topic,0,msg.offset())
            conn.execute('''INSERT INTO bronze.events (stream_epoch,topic,partition_id,kafka_offset,source_epoch,key_bytes,value_bytes,headers,kafka_timestamp,timestamp_type,payload_hash,schema_hash,parse_status,error_code) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING''',identity+(source,key,value,Jsonb(headers),stamp,kind,digest,schema,status,error))
            old=conn.execute('SELECT source_epoch,key_bytes,value_bytes,headers,kafka_timestamp,timestamp_type,payload_hash,parse_status FROM bronze.events WHERE stream_epoch=%s AND topic=%s AND partition_id=%s AND kafka_offset=%s',identity).fetchone()
            if old[:7] != (source,key,value,headers,stamp,kind,digest):
                raise RuntimeError('Transport identity collision')
            if status=='invalid' or old[7]=='invalid':
                conn.execute('INSERT INTO bronze.errors (stream_epoch,topic,partition_id,kafka_offset,error_code) VALUES (%s,%s,%s,%s,%s)',identity+('INVALID_ENVELOPE',))
                blocked=True
                break
            next_offset=msg.offset()+1
        conn.execute('UPDATE bronze.checkpoints SET next_offset=%s WHERE stream_epoch=%s AND topic=%s AND partition_id=0',(next_offset,stream,topic))
    return next_offset,blocked
