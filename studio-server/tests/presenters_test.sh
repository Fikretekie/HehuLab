#!/bin/bash
# 🎤 HehuLab Studio: make our 5 AI presenters (Rodas + the Bilen, Tigre, Kunama, Somali teachers) look like
# TV news presenters: facing the camera at a news desk, same face. Qwen-Image-Edit-2511 (Apache 2.0) on OUR GPU.
# 2 versions each + one sheet with all 10 to choose from. About 30–40 minutes, about $2. The GPU switches itself off.
# Run:  bash ~/presenters_test.sh
set -e
B=hehulab-voices-data
J=training/v2/presenters_$(date +%m%d_%H%M)
echo "🎤 HehuLab AI presenters → news photos (Qwen-Image-Edit on our GPU)"

echo "1. Uploading the test program..."
echo "IiIiUnVucyBPTiB0aGUgR1BVIG1hY2hpbmU6IHR1cm4gb3VyIDUgQUkgdGVhY2hlciBwaG90b3MgaW50byBUVi1uZXdzIHByZXNlbnRlciBwaG90b3MgKEhlaHVMYWIgU3R1ZGlvKS4KUXdlbi1JbWFnZS1FZGl0LTI1MTEgKEFsaWJhYmEsIEFwYWNoZSAyLjA6IGNvbW1lcmNpYWwgdXNlIE9LKSBrZWVwcyB0aGUgZmFjZSwgaGFpciBhbmQgZHJlc3MgYW5kIGNoYW5nZXMgdGhlIHBvc2UgYW5kCnBsYWNlOiBmYWNpbmcgdGhlIGNhbWVyYSBhdCBhIG5ld3MgZGVzay4gMiB2ZXJzaW9ucyBwZXIgcHJlc2VudGVyICsgb25lIGNvbnRhY3Qgc2hlZXQgd2l0aCBhbGwgb2YgdGhlbS4iIiIKaW1wb3J0IGpzb24sIG9zLCBzdWJwcm9jZXNzLCBzeXMsIHRpbWUKZnJvbSBwYXRobGliIGltcG9ydCBQYXRoCgpCLCBKID0gc3lzLmFyZ3ZbMV0sIHN5cy5hcmd2WzJdClQwID0gdGltZS50aW1lKCkKVyA9IFBhdGgoIi9vcHQvZGxhbWkvbnZtZS9wcmVzIikgaWYgUGF0aCgiL29wdC9kbGFtaS9udm1lIikuZXhpc3RzKCkgZWxzZSBQYXRoKCIvZGF0YS9wcmVzIikKVy5ta2RpcihwYXJlbnRzPVRydWUsIGV4aXN0X29rPVRydWUpClNSQyA9IHsgICMgdGhlIHBob3RvcyBhbHJlYWR5IG1hZGUgZm9yIHRoZSB0ZWFjaGVycyAoc3RhZ2luZyBiYWNrdXAgb2YgTm92IDI1KQogICAgInJvZGFzIjogImJhY2t1cHMvc3RhZ2luZy0yMDI2MTEyNS0xMjQwL2ltYWdlcy9yb2Rhcy5qcGciLAogICAgImJpbGVuIjogImJhY2t1cHMvc3RhZ2luZy0yMDI2MTEyNS0xMjQwL2ltYWdlcy90ZWFjaGVycy9iaWxlbi5qcGciLAogICAgInRpZ3JlIjogImJhY2t1cHMvc3RhZ2luZy0yMDI2MTEyNS0xMjQwL2ltYWdlcy90ZWFjaGVycy90aWdyZS5qcGciLAogICAgImt1bmFtYSI6ICJiYWNrdXBzL3N0YWdpbmctMjAyNjExMjUtMTI0MC9pbWFnZXMvdGVhY2hlcnMva3VuYW1hLmpwZyIsCiAgICAic29tYWxpIjogImJhY2t1cHMvc3RhZ2luZy0yMDI2MTEyNS0xMjQwL2ltYWdlcy90ZWFjaGVycy9zb21hbGkuanBnIiwKfQpQUk9NUFQgPSAoIk1ha2UgdGhpcyBzYW1lIHdvbWFuIGEgVFYgbmV3cyBwcmVzZW50ZXIuIFNoZSBzaXRzIGF0IGEgbW9kZXJuIG5ld3MgZGVzayBpbiBhIGJyaWdodCBUViBuZXdzIHN0dWRpbyBhbmQgbG9va3MgIgogICAgICAgICAgInN0cmFpZ2h0IGludG8gdGhlIGNhbWVyYSwgaGVhZCBhbmQgc2hvdWxkZXJzLCBmcmllbmRseSBjYWxtIGZhY2Ugd2l0aCBoZXIgbW91dGggY2xvc2VkLCBoYW5kcyByZXN0aW5nIG9uIHRoZSAiCiAgICAgICAgICAiZGVzay4gS2VlcCBoZXIgZmFjZSwgc2tpbiB0b25lLCBoYWlyIGFuZCB0cmFkaXRpb25hbCBkcmVzcyBleGFjdGx5IHRoZSBzYW1lLiBQaG90b3JlYWxpc3RpYywgc2hhcnAsIHNvZnQgIgogICAgICAgICAgInN0dWRpbyBsaWdodCwgd2lkZSAxNjo5IFRWIGZyYW1lIHdpdGggaGVyIGluIHRoZSBjZW50ZXIuIikKCgpkZWYgbG9nKG0pOgogICAgcHJpbnQoZiJ7dGltZS5zdHJmdGltZSgnJUg6JU06JVMnKX0gW3tpbnQoKHRpbWUudGltZSgpIC0gVDApIC8gNjApfSBtaW5dIHttfSIsIGZsdXNoPVRydWUpCgoKZGVmIHNoKGNtZCwgKiprdyk6CiAgICByID0gc3VicHJvY2Vzcy5ydW4oY21kLCBjYXB0dXJlX291dHB1dD1UcnVlLCB0ZXh0PVRydWUsICoqa3cpCiAgICBpZiByLnJldHVybmNvZGU6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKChyLnN0ZG91dFstMTUwMDpdICsgci5zdGRlcnJbLTI1MDA6XSkuc3RyaXAoKSkKICAgIHJldHVybiByLnN0ZG91dAoKCmxvZygi8J+TpiAxLzMgSW5zdGFsbGluZyB0aGUgaW1hZ2UgZWRpdG9yICh+NSBtaW4pIGFuZCBkb3dubG9hZGluZyBRd2VuLUltYWdlLUVkaXQgKH41NSBHQiwgfjEwIG1pbikuLi4iKQpWID0gUGF0aCgiL29wdC9xaWUiKQpzaChbInV2IiwgInZlbnYiLCAiLXAiLCAiMy4xMSIsIHN0cihWKV0pCnB5ID0gc3RyKFYgLyAiYmluL3B5dGhvbiIpCiMgT05FIGluc3RhbGwgZnJvbSBQeVBJIHdpdGggZml4ZWQgdmVyc2lvbnMgdGhhdCBmaXQgdG9nZXRoZXIgKHRlc3RlZCBvbiBEZWMgOCBpbiBhIGNsZWFuIFB5dGhvbiAzLjExOgojIHRvcmNoIDIuNi4wK2N1MTI0LCB0cmFuc2Zvcm1lcnMgNC41Ny42LCBkaWZmdXNlcnMgMC4zOC4wIC0+IGV2ZXJ5IGltcG9ydCBiZWxvdyB3b3JrcykKc2goWyJ1diIsICJwaXAiLCAiaW5zdGFsbCIsICItcCIsIHB5LCAidG9yY2g9PTIuNi4wIiwgInRvcmNodmlzaW9uPT0wLjIxLjAiLCAiZGlmZnVzZXJzPT0wLjM4LjAiLCAidHJhbnNmb3JtZXJzPj00LjU3LDw1IiwKICAgICJhY2NlbGVyYXRlIiwgImJpdHNhbmRieXRlcyIsICJzYWZldGVuc29ycyIsICJzZW50ZW5jZXBpZWNlIiwgInBpbGxvdyIsICJodWdnaW5nZmFjZV9odWJbaGZfdHJhbnNmZXJdIl0pCiMgcHJlLWNoZWNrIEJFRk9SRSB0aGUgNTUgR0IgZG93bmxvYWQ6IGlmIGFueXRoaW5nIGlzIG1pc3NpbmcsIHRoZSBsb2cgc2hvd3MgdGhlIHJlYWwgcmVhc29uCnIgPSBzdWJwcm9jZXNzLnJ1bihbcHksICItYyIsICJpbXBvcnQgdG9yY2gsIHRyYW5zZm9ybWVycywgZGlmZnVzZXJzOyBwcmludCh0b3JjaC5fX3ZlcnNpb25fXywgdG9yY2guY3VkYS5pc19hdmFpbGFibGUoKSwgIgogICAgICAgICAgICAgICAgICAgICJ0cmFuc2Zvcm1lcnMuX192ZXJzaW9uX18sIGRpZmZ1c2Vycy5fX3ZlcnNpb25fXyk7IGltcG9ydCB0cmFuc2Zvcm1lcnMubW9kZWxzLnF3ZW4yXzVfdmwubW9kZWxpbmdfcXdlbjJfNV92bDsgIgogICAgICAgICAgICAgICAgICAgICJmcm9tIGRpZmZ1c2VycyBpbXBvcnQgUXdlbkltYWdlRWRpdFBsdXNQaXBlbGluZSwgUXdlbkltYWdlVHJhbnNmb3JtZXIyRE1vZGVsOyBwcmludCgnSU1QT1JUU19PSycpIl0sCiAgICAgICAgICAgICAgICAgICBjYXB0dXJlX291dHB1dD1UcnVlLCB0ZXh0PVRydWUpCmxvZygiICAgcHJlLWNoZWNrOiAiICsgKHIuc3Rkb3V0LnN0cmlwKCkucmVwbGFjZSgiXG4iLCAiIMK3ICIpIG9yICIobm90aGluZykiKSkKaWYgIklNUE9SVFNfT0siIG5vdCBpbiByLnN0ZG91dDoKICAgIGxvZygi4p2MIHRoZSBpbWFnZSBlZGl0b3IgZGlkIG5vdCBpbnN0YWxsIHJpZ2h0OlxuIiArIHIuc3RkZXJyWy0zMDAwOl0pCiAgICBsb2coIuKdjCBKT0IgRkFJTEVEIikKICAgIHN5cy5leGl0KDEpCmZvciBuYW1lLCBrZXkgaW4gU1JDLml0ZW1zKCk6CiAgICBzaChbImF3cyIsICJzMyIsICJjcCIsIGYiczM6Ly97Qn0ve2tleX0iLCBzdHIoVyAvIGYie25hbWV9LmpwZyIpLCAiLS1vbmx5LXNob3ctZXJyb3JzIl0pCmxvZygiICAg4pyFIGluc3RhbGxlZDsgcGhvdG9zOiAiICsgIiwgIi5qb2luKFNSQykpCgpHRU4gPSBXIC8gImdlbi5weSIKR0VOLndyaXRlX3RleHQocicnJwppbXBvcnQgc3lzLCB0aW1lLCB0b3JjaApmcm9tIHBhdGhsaWIgaW1wb3J0IFBhdGgKZnJvbSBQSUwgaW1wb3J0IEltYWdlLCBJbWFnZUZpbHRlcgpXID0gUGF0aChzeXMuYXJndlsxXSk7IG5hbWVzID0gc3lzLmFyZ3ZbMl0uc3BsaXQoIiwiKTsgcHJvbXB0ID0gc3lzLmFyZ3ZbM10KTSA9ICJRd2VuL1F3ZW4tSW1hZ2UtRWRpdC0yNTExIgpmcm9tIGRpZmZ1c2VycyBpbXBvcnQgUXdlbkltYWdlRWRpdFBsdXNQaXBlbGluZSwgUXdlbkltYWdlVHJhbnNmb3JtZXIyRE1vZGVsCmZyb20gZGlmZnVzZXJzIGltcG9ydCBCaXRzQW5kQnl0ZXNDb25maWcgYXMgRFEKZnJvbSB0cmFuc2Zvcm1lcnMgaW1wb3J0IFF3ZW4yXzVfVkxGb3JDb25kaXRpb25hbEdlbmVyYXRpb24sIEJpdHNBbmRCeXRlc0NvbmZpZyBhcyBUUQpxID0gZGljdChsb2FkX2luXzRiaXQ9VHJ1ZSwgYm5iXzRiaXRfcXVhbnRfdHlwZT0ibmY0IiwgYm5iXzRiaXRfY29tcHV0ZV9kdHlwZT10b3JjaC5iZmxvYXQxNikKdDAgPSB0aW1lLnRpbWUoKQp0ciA9IFF3ZW5JbWFnZVRyYW5zZm9ybWVyMkRNb2RlbC5mcm9tX3ByZXRyYWluZWQoTSwgc3ViZm9sZGVyPSJ0cmFuc2Zvcm1lciIsIHF1YW50aXphdGlvbl9jb25maWc9RFEoKipxKSwgdG9yY2hfZHR5cGU9dG9yY2guYmZsb2F0MTYpCnRlID0gUXdlbjJfNV9WTEZvckNvbmRpdGlvbmFsR2VuZXJhdGlvbi5mcm9tX3ByZXRyYWluZWQoTSwgc3ViZm9sZGVyPSJ0ZXh0X2VuY29kZXIiLCBxdWFudGl6YXRpb25fY29uZmlnPVRRKCoqcSksIHRvcmNoX2R0eXBlPXRvcmNoLmJmbG9hdDE2KQpwaXBlID0gUXdlbkltYWdlRWRpdFBsdXNQaXBlbGluZS5mcm9tX3ByZXRyYWluZWQoTSwgdHJhbnNmb3JtZXI9dHIsIHRleHRfZW5jb2Rlcj10ZSwgdG9yY2hfZHR5cGU9dG9yY2guYmZsb2F0MTYpCnRyeToKICAgIHBpcGUudG8oImN1ZGEiKQpleGNlcHQgRXhjZXB0aW9uIGFzIGU6ICAjIHNvbWUgdmVyc2lvbnMgZG8gbm90IG1vdmUgNC1iaXQgcGFydHMgd2l0aCAudG8oKTogbGV0IGRpZmZ1c2VycyBwbGFjZSB0aGVtCiAgICBwcmludCgibm90ZTogbW9kZWwgb2ZmbG9hZCIsIHN0cihlKVs6MTIwXSwgZmx1c2g9VHJ1ZSkKICAgIHBpcGUuZW5hYmxlX21vZGVsX2NwdV9vZmZsb2FkKCkKcHJpbnQoZiJNT0RFTF9SRUFEWSB7dGltZS50aW1lKCkgLSB0MDouMGZ9IiwgZmx1c2g9VHJ1ZSkKZm9yIG4gaW4gbmFtZXM6CiAgICBzcmMgPSBJbWFnZS5vcGVuKFcgLyBmIntufS5qcGciKS5jb252ZXJ0KCJSR0IiKQogICAgIyBhIHdpZGUgMTY6OSBjYW52YXM6IGhlciBwaG90byBpbiB0aGUgbWlkZGxlLCBhIHNvZnQgYmx1cnJlZCBjb3B5IGJlaGluZCAodGhlIGVkaXRvciB0aGVuIGJ1aWxkcyB0aGUgc3R1ZGlvKQogICAgYmcgPSBzcmMucmVzaXplKCgxMzQ0LCBpbnQoMTM0NCAqIHNyYy5oZWlnaHQgLyBzcmMud2lkdGgpKSkuY3JvcCgoMCwgMCwgMTM0NCwgNzY4KSkuZmlsdGVyKEltYWdlRmlsdGVyLkdhdXNzaWFuQmx1cigzMCkpCiAgICBmZyA9IHNyYy5yZXNpemUoKGludCg3NjggKiBzcmMud2lkdGggLyBzcmMuaGVpZ2h0KSwgNzY4KSk7IGJnLnBhc3RlKGZnLCAoKDEzNDQgLSBmZy53aWR0aCkgLy8gMiwgMCkpCiAgICBmb3Igc2VlZCBpbiAoMSwgMik6CiAgICAgICAgdCA9IHRpbWUudGltZSgpCiAgICAgICAgdHJ5OgogICAgICAgICAgICBpbWcgPSBwaXBlKGltYWdlPVtiZ10sIHByb21wdD1wcm9tcHQsIG5lZ2F0aXZlX3Byb21wdD0iICIsIHRydWVfY2ZnX3NjYWxlPTQuMCwgZ3VpZGFuY2Vfc2NhbGU9MS4wLCBudW1faW5mZXJlbmNlX3N0ZXBzPTQwLAogICAgICAgICAgICAgICAgICAgICAgIGdlbmVyYXRvcj10b3JjaC5HZW5lcmF0b3IoImN1ZGEiKS5tYW51YWxfc2VlZChzZWVkKSwgaGVpZ2h0PTc2OCwgd2lkdGg9MTM0NCkuaW1hZ2VzWzBdCiAgICAgICAgICAgIG91dCA9IFcgLyBmIntufV9uZXdzX3tzZWVkfS5qcGciOyBpbWcuc2F2ZShvdXQsIHF1YWxpdHk9OTIpCiAgICAgICAgICAgIHByaW50KGYiSU1HX0RPTkUge291dC5uYW1lfSB7dGltZS50aW1lKCkgLSB0Oi4wZn0iLCBmbHVzaD1UcnVlKQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb24gYXMgZToKICAgICAgICAgICAgcHJpbnQoZiJJTUdfRkFJTCB7bn1fe3NlZWR9IHtzdHIoZSlbOjMwMF19IiwgZmx1c2g9VHJ1ZSkKJycnKQpsb2coIvCfjqggMi8zIE1ha2luZyB0aGUgbmV3cyBwaG90b3MgKDIgcGVyIHByZXNlbnRlcikuLi4iKQplbnYgPSBkaWN0KG9zLmVudmlyb24sIEhGX0hVQl9FTkFCTEVfSEZfVFJBTlNGRVI9IjEiLCBIRl9IT01FPXN0cihXIC8gImhmIikpCnAgPSBzdWJwcm9jZXNzLlBvcGVuKFtweSwgc3RyKEdFTiksIHN0cihXKSwgIiwiLmpvaW4oU1JDKSwgUFJPTVBUXSwgc3Rkb3V0PXN1YnByb2Nlc3MuUElQRSwgc3RkZXJyPXN1YnByb2Nlc3MuU1RET1VULCB0ZXh0PVRydWUsIGVudj1lbnYpCm1hZGUsIHRhaWwgPSBbXSwgW10KZm9yIGxpbmUgaW4gcC5zdGRvdXQ6CiAgICB0YWlsID0gKHRhaWwgKyBbbGluZS5yc3RyaXAoKV0pWy0yNTpdCiAgICBpZiBsaW5lLnN0YXJ0c3dpdGgoIk1PREVMX1JFQURZIik6CiAgICAgICAgbG9nKGYiICAg4pyFIG1vZGVsIHJlYWR5IGluIHtsaW5lLnNwbGl0KClbMV19IHMiKQogICAgZWxpZiBsaW5lLnN0YXJ0c3dpdGgoIklNR19ET05FIik6CiAgICAgICAgXywgbmFtZSwgcyA9IGxpbmUuc3BsaXQoKQogICAgICAgIG1hZGUuYXBwZW5kKG5hbWUpCiAgICAgICAgc2goWyJhd3MiLCAiczMiLCAiY3AiLCBzdHIoVyAvIG5hbWUpLCBmInMzOi8ve0J9L3tKfS9waG90b3Mve25hbWV9IiwgIi0tb25seS1zaG93LWVycm9ycyJdKQogICAgICAgIGxvZyhmIiAgIPCflrzvuI8ge25hbWV9ICh7c30gcykiKQogICAgZWxpZiBsaW5lLnN0YXJ0c3dpdGgoIklNR19GQUlMIik6CiAgICAgICAgbG9nKCIgICDimqDvuI8gIiArIGxpbmUuc3RyaXAoKVs6MzAwXSkKcC53YWl0KCkKaWYgbm90IG1hZGU6CiAgICBsb2coIuKdjCBubyBwaG90b3MuIExhc3QgbGluZXM6XG4iICsgIlxuIi5qb2luKHRhaWwpKQogICAgbG9nKCLinYwgSk9CIEZBSUxFRCIpCiAgICBzeXMuZXhpdCgxKQoKbG9nKCLwn5eC77iPIDMvMyBPbmUgc2hlZXQgd2l0aCBhbGwgb2YgdGhlbS4uLiIpCm9yZGVyID0gW2Yie259X25ld3Nfe3N9LmpwZyIgZm9yIG4gaW4gU1JDIGZvciBzIGluICgxLCAyKV0KdGlsZXMgPSBbXQpmb3IgbmFtZSBpbiBvcmRlcjoKICAgIHNyYyA9IFcgLyBuYW1lIGlmIChXIC8gbmFtZSkuZXhpc3RzKCkgZWxzZSBOb25lCiAgICB0ID0gVyAvIGYidF97bmFtZX0iCiAgICBsYWJlbCA9IG5hbWUucmVwbGFjZSgiX25ld3NfIiwgIiDCtyB2ZXJzaW9uICIpLnJlcGxhY2UoIi5qcGciLCAiIikKICAgIGlmIHNyYzoKICAgICAgICBzaChbImZmbXBlZyIsICIteSIsICItbG9nbGV2ZWwiLCAiZXJyb3IiLCAiLWkiLCBzdHIoc3JjKSwgIi12ZiIsCiAgICAgICAgICAgIGYic2NhbGU9NjcyOjM4NCxkcmF3dGV4dD1mb250PSdEZWphVnUgU2Fucyc6dGV4dD0ne2xhYmVsfSc6Zm9udHNpemU9MjY6Zm9udGNvbG9yPXdoaXRlOmJveD0xOmJveGNvbG9yPWJsYWNrQDAuNjp4PTEyOnk9MTIiLCBzdHIodCldKQogICAgZWxzZToKICAgICAgICBzaChbImZmbXBlZyIsICIteSIsICItbG9nbGV2ZWwiLCAiZXJyb3IiLCAiLWYiLCAibGF2ZmkiLCAiLWkiLCAiY29sb3I9Yz1ncmF5OnM9NjcyeDM4NCIsICItZnJhbWVzOnYiLCAiMSIsICItdmYiLAogICAgICAgICAgICBmImRyYXd0ZXh0PWZvbnQ9J0RlamFWdSBTYW5zJzp0ZXh0PSd7bGFiZWx9IChmYWlsZWQpJzpmb250c2l6ZT0yNjpmb250Y29sb3I9d2hpdGU6eD0xMjp5PTEyIiwgc3RyKHQpXSkKICAgIHRpbGVzLmFwcGVuZCh0KQphcmdzID0gW10KZm9yIHQgaW4gdGlsZXM6CiAgICBhcmdzICs9IFsiLWkiLCBzdHIodCldCnNoKFsiZmZtcGVnIiwgIi15IiwgIi1sb2dsZXZlbCIsICJlcnJvciIsICphcmdzLCAiLWZpbHRlcl9jb21wbGV4IiwKICAgICIiLmpvaW4oZiJbe2l9OnZdIiBmb3IgaSBpbiByYW5nZShsZW4odGlsZXMpKSkgKyBmInhzdGFjaz1pbnB1dHM9e2xlbih0aWxlcyl9OmxheW91dD0iICsKICAgICJ8Ii5qb2luKGYieyhpICUgMikgKiA2NzJ9X3soaSAvLyAyKSAqIDM4NH0iIGZvciBpIGluIHJhbmdlKGxlbih0aWxlcykpKSwgIi1xOnYiLCAiMyIsIHN0cihXIC8gImFsbF9wcmVzZW50ZXJzLmpwZyIpXSkKc2goWyJhd3MiLCAiczMiLCAiY3AiLCBzdHIoVyAvICJhbGxfcHJlc2VudGVycy5qcGciKSwgZiJzMzovL3tCfS97Sn0vcGhvdG9zL2FsbF9wcmVzZW50ZXJzLmpwZyIsICItLW9ubHktc2hvdy1lcnJvcnMiXSkKbG9nKGYi4pyFIEpPQiBET05FIHtsZW4obWFkZSl9IHBob3RvcyIpCg==" | base64 -d | aws s3 cp - s3://$B/$J/presenters_run.py --only-show-errors
echo "   ✓"

echo "2. Finding the GPU machine image..."
AMI=$(aws ec2 describe-images --owners amazon --filters "Name=name,Values=Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 24.04)*" "Name=state,Values=available" --query 'sort_by(Images,&CreationDate)[-1].ImageId' --output text)
echo "   $AMI"

cat > /tmp/pres_userdata.sh <<UDEND
#!/bin/bash
exec > /var/log/hehu.log 2>&1
shutdown -h +120
( while true; do aws s3 cp /var/log/hehu.log s3://$B/$J/log.txt --only-show-errors; sleep 15; done ) &
export DEBIAN_FRONTEND=noninteractive
echo "\$(date +%H:%M:%S) [0 min] 🖥️ GPU: \$(nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader)"
apt-get -o DPkg::Lock::Timeout=600 update -qq
apt-get -o DPkg::Lock::Timeout=600 install -y -qq ffmpeg git python3-pip libgl1 build-essential fonts-noto-core >/dev/null
pip3 install -q --break-system-packages uv boto3 "huggingface_hub[cli,hf_transfer]" 2>/dev/null || pip3 install -q uv boto3 "huggingface_hub[cli,hf_transfer]"
mkdir -p /opt/studio
aws s3 cp s3://$B/studio/worker/ /opt/studio/ --recursive --exclude "*" --include "*.py" --only-show-errors
aws s3 cp s3://$B/$J/presenters_run.py /opt/presenters_run.py --only-show-errors
python3 /opt/presenters_run.py $B $J || echo "❌ JOB FAILED"
sleep 20
aws s3 cp /var/log/hehu.log s3://$B/$J/log.txt --only-show-errors
shutdown -h now
UDEND

echo "3. Renting the GPU machine (about \$2 an hour, switches itself off)..."
ID=""
# AWS sometimes has no free GPUs. Keep trying for up to 30 minutes, every zone:
#   L40S (g6e, 48 GB, both videos) first, then L4 (g6, 24 GB, only the still video) as a backup.
SUBNETS=$(aws ec2 describe-subnets --filters Name=default-for-az,Values=true --query 'Subnets[].[SubnetId,AvailabilityZone]' --output text)
QUOTA=0
for ROUND in $(seq 1 20); do
  for TYPE in g6e.2xlarge g6e.xlarge; do
    while read -r SN AZ; do
      [ -z "$SN" ] && continue
      ID=$(aws ec2 run-instances --image-id $AMI --instance-type $TYPE --count 1 --subnet-id $SN \
            --iam-instance-profile Name=hehu-gpu-profile --instance-initiated-shutdown-behavior terminate \
            --block-device-mappings '[{"DeviceName":"/dev/sda1","Ebs":{"VolumeSize":250,"VolumeType":"gp3","Throughput":500,"Iops":6000,"DeleteOnTermination":true}}]' \
            --user-data file:///tmp/pres_userdata.sh \
            --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=hehu-presenters-test}]' \
            --query 'Instances[0].InstanceId' --output text 2>/tmp/run_err.txt) && break 3
      ID=""
      if grep -q VcpuLimitExceeded /tmp/run_err.txt; then QUOTA=1; break 2; fi
    done <<< "$SUBNETS"
  done
  if [ "$QUOTA" = 1 ]; then
    echo "   round $ROUND: the last GPU machine is still switching off ($(date +%H:%M)); waiting 90 seconds..."; QUOTA=0
  else
    echo "   round $ROUND: no free GPU in any zone right now ($(date +%H:%M)); trying again in 90 seconds..."
  fi
  sleep 90
done
[ -n "$ID" ] || { echo "   STOP: no GPU for 30 minutes (another GPU machine is on, or AWS has none free). Try again later."; exit 1; }
echo "   ✅ $ID ($TYPE in $AZ)"

echo "4. Live progress (every 20 seconds)..."
SEEN=0; START=$(date +%s)
while true; do
  if aws s3 cp s3://$B/$J/log.txt /tmp/pres_log.txt --only-show-errors 2>/dev/null; then
    N=$(wc -l < /tmp/pres_log.txt)
    if [ "$N" -gt "$SEEN" ]; then echo; sed -n "$((SEEN+1)),${N}p" /tmp/pres_log.txt | grep -E "min\]|❌|⚠️" | cut -c1-200; SEEN=$N; fi
    grep -q "JOB DONE\|JOB FAILED" /tmp/pres_log.txt && break
  fi
  S=$(aws ec2 describe-instances --instance-ids $ID --query 'Reservations[0].Instances[0].State.Name' --output text 2>/dev/null || true)
  [ "$S" = "terminated" ] || [ "$S" = "shutting-down" ] && { echo; echo "   (machine switched off)"; break; }
  [ $(( $(date +%s) - START )) -gt 7200 ] && { echo; echo "   (2 hours passed; the machine still switches itself off)"; break; }
  printf "."; sleep 20
done
MIN=$(( ($(date +%s) - START) / 60 ))

echo
echo "5. Look and choose (links work for 1 hour):"
if aws s3 ls s3://$B/$J/photos/all_presenters.jpg >/dev/null 2>&1; then
  echo "   🗂️ all presenters on one sheet:"
  echo "   $(aws s3 presign s3://$B/$J/photos/all_presenters.jpg --expires-in 3600)"
else
  echo "   ❌ no sheet. Last lines:"; tail -30 /tmp/pres_log.txt 2>/dev/null
fi
echo "   ⏱️ about $MIN minutes · about \$$(( MIN * 224 / 6000 + 1 ))"
echo "   🖥️ GPU machine: $(aws ec2 describe-instances --instance-ids $ID --query 'Reservations[0].Instances[0].State.Name' --output text)"
