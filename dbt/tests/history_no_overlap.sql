select a.version_id from {{ ref('dim_history') }} a join {{ ref('dim_history') }} b
on a.stream_epoch=b.stream_epoch and a.entity=b.entity and a.entity_id=b.entity_id
and a.version_id<>b.version_id
where a.valid_from<coalesce(b.valid_to,'infinity'::timestamptz)
and b.valid_from<coalesce(a.valid_to,'infinity'::timestamptz)
and (a.valid_to is null or a.valid_from<a.valid_to)
and (b.valid_to is null or b.valid_from<b.valid_to)
