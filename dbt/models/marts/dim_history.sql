select h.* from {{ source('silver','dimension_history') }} h
where exists (select 1 from {{ source('silver','lineage') }} l
              where l.stream_epoch=h.stream_epoch and l.source_epoch=h.source_epoch)
