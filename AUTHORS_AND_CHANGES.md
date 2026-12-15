# Who wrote each big program, and what was changed (use this in the report)

Written by Claude (6): bigapp_log_analytics (cpu), bigapp_order_fulfilment (cpu), bigapp_frame_pipeline (memory),
bigapp_sensor_timeseries (memory), bigapp_customer_sync (io), bigapp_document_search (mixed; query count raised so the laptop CPU share is about 55%).

Written by ChatGPT (4), with these changes made by Claude:
- chatgpt_1_library_lending (cpu): none.
- chatgpt_2_tile_processor (memory): one-line bug fix (the mosaic started from a 1-D empty array and crashed at np.concatenate along axis 1).
- chatgpt_3_payment_reconciliation (io): requests per scale cut from 900 to 60 (it took 11 s at scale 1 and would make evaluation take hours).
- chatgpt_4_product_recommender (mixed): products per scale cut from 260 to 150 and features per product raised from 64 to 256, to balance waiting and computing.
- A fifth ChatGPT program (email campaign) was dropped: both versions spent most of their time waiting (1,000+ sleeping calls) and could not be balanced without rewriting.
