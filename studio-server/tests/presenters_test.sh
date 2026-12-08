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
echo "IiIiUnVucyBPTiB0aGUgR1BVIG1hY2hpbmU6IHR1cm4gb3VyIDUgQUkgdGVhY2hlciBwaG90b3MgaW50byBUVi1uZXdzIHByZXNlbnRlciBwaG90b3MgKEhlaHVMYWIgU3R1ZGlvKS4KUXdlbi1JbWFnZS1FZGl0LTI1MTEgKEFsaWJhYmEsIEFwYWNoZSAyLjA6IGNvbW1lcmNpYWwgdXNlIE9LKSBrZWVwcyB0aGUgZmFjZSwgaGFpciBhbmQgZHJlc3MgYW5kIGNoYW5nZXMgdGhlIHBvc2UgYW5kCnBsYWNlOiBmYWNpbmcgdGhlIGNhbWVyYSBhdCBhIG5ld3MgZGVzay4gMiB2ZXJzaW9ucyBwZXIgcHJlc2VudGVyICsgb25lIGNvbnRhY3Qgc2hlZXQgd2l0aCBhbGwgb2YgdGhlbS4iIiIKaW1wb3J0IGpzb24sIG9zLCBzdWJwcm9jZXNzLCBzeXMsIHRpbWUKZnJvbSBwYXRobGliIGltcG9ydCBQYXRoCgpCLCBKID0gc3lzLmFyZ3ZbMV0sIHN5cy5hcmd2WzJdClQwID0gdGltZS50aW1lKCkKVyA9IFBhdGgoIi9vcHQvZGxhbWkvbnZtZS9wcmVzIikgaWYgUGF0aCgiL29wdC9kbGFtaS9udm1lIikuZXhpc3RzKCkgZWxzZSBQYXRoKCIvZGF0YS9wcmVzIikKVy5ta2RpcihwYXJlbnRzPVRydWUsIGV4aXN0X29rPVRydWUpClNSQyA9IHsgICMgdGhlIHBob3RvcyBhbHJlYWR5IG1hZGUgZm9yIHRoZSB0ZWFjaGVycyAoc3RhZ2luZyBiYWNrdXAgb2YgTm92IDI1KQogICAgInJvZGFzIjogImJhY2t1cHMvc3RhZ2luZy0yMDI2MTEyNS0xMjQwL2ltYWdlcy9yb2Rhcy5qcGciLAogICAgImJpbGVuIjogImJhY2t1cHMvc3RhZ2luZy0yMDI2MTEyNS0xMjQwL2ltYWdlcy90ZWFjaGVycy9iaWxlbi5qcGciLAogICAgInRpZ3JlIjogImJhY2t1cHMvc3RhZ2luZy0yMDI2MTEyNS0xMjQwL2ltYWdlcy90ZWFjaGVycy90aWdyZS5qcGciLAogICAgImt1bmFtYSI6ICJiYWNrdXBzL3N0YWdpbmctMjAyNjExMjUtMTI0MC9pbWFnZXMvdGVhY2hlcnMva3VuYW1hLmpwZyIsCiAgICAic29tYWxpIjogImJhY2t1cHMvc3RhZ2luZy0yMDI2MTEyNS0xMjQwL2ltYWdlcy90ZWFjaGVycy9zb21hbGkuanBnIiwKfQpQUk9NUFQgPSAoIk1ha2UgdGhpcyBzYW1lIHdvbWFuIGEgVFYgbmV3cyBwcmVzZW50ZXIuIFNoZSBzaXRzIGF0IGEgbW9kZXJuIG5ld3MgZGVzayBpbiBhIGJyaWdodCBUViBuZXdzIHN0dWRpbyBhbmQgbG9va3MgIgogICAgICAgICAgInN0cmFpZ2h0IGludG8gdGhlIGNhbWVyYSwgaGVhZCBhbmQgc2hvdWxkZXJzLCBmcmllbmRseSBjYWxtIGZhY2Ugd2l0aCBoZXIgbW91dGggY2xvc2VkLCBoYW5kcyByZXN0aW5nIG9uIHRoZSAiCiAgICAgICAgICAiZGVzay4gS2VlcCBoZXIgZmFjZSwgc2tpbiB0b25lLCBoYWlyIGFuZCB0cmFkaXRpb25hbCBkcmVzcyBleGFjdGx5IHRoZSBzYW1lLiBQaG90b3JlYWxpc3RpYywgc2hhcnAsIHNvZnQgIgogICAgICAgICAgInN0dWRpbyBsaWdodCwgd2lkZSAxNjo5IFRWIGZyYW1lIHdpdGggaGVyIGluIHRoZSBjZW50ZXIuIikKCgpkZWYgbG9nKG0pOgogICAgcHJpbnQoZiJ7dGltZS5zdHJmdGltZSgnJUg6JU06JVMnKX0gW3tpbnQoKHRpbWUudGltZSgpIC0gVDApIC8gNjApfSBtaW5dIHttfSIsIGZsdXNoPVRydWUpCgoKZGVmIHNoKGNtZCwgKiprdyk6CiAgICByID0gc3VicHJvY2Vzcy5ydW4oY21kLCBjYXB0dXJlX291dHB1dD1UcnVlLCB0ZXh0PVRydWUsICoqa3cpCiAgICBpZiByLnJldHVybmNvZGU6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKChyLnN0ZG91dFstMTUwMDpdICsgci5zdGRlcnJbLTI1MDA6XSkuc3RyaXAoKSkKICAgIHJldHVybiByLnN0ZG91dAoKCmxvZygi8J+TpiAxLzMgSW5zdGFsbGluZyB0aGUgaW1hZ2UgZWRpdG9yICh+NSBtaW4pIGFuZCBkb3dubG9hZGluZyBRd2VuLUltYWdlLUVkaXQgKH41NSBHQiwgfjEwIG1pbikuLi4iKQpWID0gUGF0aCgiL29wdC9xaWUiKQpzaChbInV2IiwgInZlbnYiLCAiLXAiLCAiMy4xMSIsIHN0cihWKV0pCnB5ID0gc3RyKFYgLyAiYmluL3B5dGhvbiIpCnNoKFsidXYiLCAicGlwIiwgImluc3RhbGwiLCAiLXAiLCBweSwgInRvcmNoPT0yLjUuMSIsICJ0b3JjaHZpc2lvbj09MC4yMC4xIiwgIi0taW5kZXgtdXJsIiwgImh0dHBzOi8vZG93bmxvYWQucHl0b3JjaC5vcmcvd2hsL2N1MTI0Il0pCiMgZml4ZWQsIHJlbGVhc2VkIHZlcnNpb25zIHRoYXQgZml0IHRvZ2V0aGVyIChjaGVja2VkIHdpdGggdXYgcGlwIGNvbXBpbGUgb24gRGVjIDg6IGRpZmZ1c2VycyAwLjM4LjAsCiMgdHJhbnNmb3JtZXJzIDQuNTcuNiwgaHVnZ2luZ2ZhY2UtaHViIDAuMzYuMikg4oCUIHRoZSBuZXdlc3QgZGlmZnVzZXJzIGZyb20gR2l0SHViIG5lZWRzIHRyYW5zZm9ybWVycyA1IGFuZCBjbGFzaGVzCnNoKFsidXYiLCAicGlwIiwgImluc3RhbGwiLCAiLXAiLCBweSwgImRpZmZ1c2Vycz09MC4zOC4wIiwgInRyYW5zZm9ybWVycz49NC41Nyw8NSIsICJhY2NlbGVyYXRlIiwgImJpdHNhbmRieXRlcyIsCiAgICAic2FmZXRlbnNvcnMiLCAic2VudGVuY2VwaWVjZSIsICJwaWxsb3ciLCAiaHVnZ2luZ2ZhY2VfaHViW2hmX3RyYW5zZmVyXSJdKQpmb3IgbmFtZSwga2V5IGluIFNSQy5pdGVtcygpOgogICAgc2goWyJhd3MiLCAiczMiLCAiY3AiLCBmInMzOi8ve0J9L3trZXl9Iiwgc3RyKFcgLyBmIntuYW1lfS5qcGciKSwgIi0tb25seS1zaG93LWVycm9ycyJdKQpsb2coIiAgIOKchSBpbnN0YWxsZWQ7IHBob3RvczogIiArICIsICIuam9pbihTUkMpKQoKR0VOID0gVyAvICJnZW4ucHkiCkdFTi53cml0ZV90ZXh0KHInJycKaW1wb3J0IHN5cywgdGltZSwgdG9yY2gKZnJvbSBwYXRobGliIGltcG9ydCBQYXRoCmZyb20gUElMIGltcG9ydCBJbWFnZSwgSW1hZ2VGaWx0ZXIKVyA9IFBhdGgoc3lzLmFyZ3ZbMV0pOyBuYW1lcyA9IHN5cy5hcmd2WzJdLnNwbGl0KCIsIik7IHByb21wdCA9IHN5cy5hcmd2WzNdCk0gPSAiUXdlbi9Rd2VuLUltYWdlLUVkaXQtMjUxMSIKZnJvbSBkaWZmdXNlcnMgaW1wb3J0IFF3ZW5JbWFnZUVkaXRQbHVzUGlwZWxpbmUsIFF3ZW5JbWFnZVRyYW5zZm9ybWVyMkRNb2RlbApmcm9tIGRpZmZ1c2VycyBpbXBvcnQgQml0c0FuZEJ5dGVzQ29uZmlnIGFzIERRCmZyb20gdHJhbnNmb3JtZXJzIGltcG9ydCBRd2VuMl81X1ZMRm9yQ29uZGl0aW9uYWxHZW5lcmF0aW9uLCBCaXRzQW5kQnl0ZXNDb25maWcgYXMgVFEKcSA9IGRpY3QobG9hZF9pbl80Yml0PVRydWUsIGJuYl80Yml0X3F1YW50X3R5cGU9Im5mNCIsIGJuYl80Yml0X2NvbXB1dGVfZHR5cGU9dG9yY2guYmZsb2F0MTYpCnQwID0gdGltZS50aW1lKCkKdHIgPSBRd2VuSW1hZ2VUcmFuc2Zvcm1lcjJETW9kZWwuZnJvbV9wcmV0cmFpbmVkKE0sIHN1YmZvbGRlcj0idHJhbnNmb3JtZXIiLCBxdWFudGl6YXRpb25fY29uZmlnPURRKCoqcSksIHRvcmNoX2R0eXBlPXRvcmNoLmJmbG9hdDE2KQp0ZSA9IFF3ZW4yXzVfVkxGb3JDb25kaXRpb25hbEdlbmVyYXRpb24uZnJvbV9wcmV0cmFpbmVkKE0sIHN1YmZvbGRlcj0idGV4dF9lbmNvZGVyIiwgcXVhbnRpemF0aW9uX2NvbmZpZz1UUSgqKnEpLCB0b3JjaF9kdHlwZT10b3JjaC5iZmxvYXQxNikKcGlwZSA9IFF3ZW5JbWFnZUVkaXRQbHVzUGlwZWxpbmUuZnJvbV9wcmV0cmFpbmVkKE0sIHRyYW5zZm9ybWVyPXRyLCB0ZXh0X2VuY29kZXI9dGUsIHRvcmNoX2R0eXBlPXRvcmNoLmJmbG9hdDE2KQp0cnk6CiAgICBwaXBlLnRvKCJjdWRhIikKZXhjZXB0IEV4Y2VwdGlvbiBhcyBlOiAgIyBzb21lIHZlcnNpb25zIGRvIG5vdCBtb3ZlIDQtYml0IHBhcnRzIHdpdGggLnRvKCk6IGxldCBkaWZmdXNlcnMgcGxhY2UgdGhlbQogICAgcHJpbnQoIm5vdGU6IG1vZGVsIG9mZmxvYWQiLCBzdHIoZSlbOjEyMF0sIGZsdXNoPVRydWUpCiAgICBwaXBlLmVuYWJsZV9tb2RlbF9jcHVfb2ZmbG9hZCgpCnByaW50KGYiTU9ERUxfUkVBRFkge3RpbWUudGltZSgpIC0gdDA6LjBmfSIsIGZsdXNoPVRydWUpCmZvciBuIGluIG5hbWVzOgogICAgc3JjID0gSW1hZ2Uub3BlbihXIC8gZiJ7bn0uanBnIikuY29udmVydCgiUkdCIikKICAgICMgYSB3aWRlIDE2OjkgY2FudmFzOiBoZXIgcGhvdG8gaW4gdGhlIG1pZGRsZSwgYSBzb2Z0IGJsdXJyZWQgY29weSBiZWhpbmQgKHRoZSBlZGl0b3IgdGhlbiBidWlsZHMgdGhlIHN0dWRpbykKICAgIGJnID0gc3JjLnJlc2l6ZSgoMTM0NCwgaW50KDEzNDQgKiBzcmMuaGVpZ2h0IC8gc3JjLndpZHRoKSkpLmNyb3AoKDAsIDAsIDEzNDQsIDc2OCkpLmZpbHRlcihJbWFnZUZpbHRlci5HYXVzc2lhbkJsdXIoMzApKQogICAgZmcgPSBzcmMucmVzaXplKChpbnQoNzY4ICogc3JjLndpZHRoIC8gc3JjLmhlaWdodCksIDc2OCkpOyBiZy5wYXN0ZShmZywgKCgxMzQ0IC0gZmcud2lkdGgpIC8vIDIsIDApKQogICAgZm9yIHNlZWQgaW4gKDEsIDIpOgogICAgICAgIHQgPSB0aW1lLnRpbWUoKQogICAgICAgIHRyeToKICAgICAgICAgICAgaW1nID0gcGlwZShpbWFnZT1bYmddLCBwcm9tcHQ9cHJvbXB0LCBuZWdhdGl2ZV9wcm9tcHQ9IiAiLCB0cnVlX2NmZ19zY2FsZT00LjAsIGd1aWRhbmNlX3NjYWxlPTEuMCwgbnVtX2luZmVyZW5jZV9zdGVwcz00MCwKICAgICAgICAgICAgICAgICAgICAgICBnZW5lcmF0b3I9dG9yY2guR2VuZXJhdG9yKCJjdWRhIikubWFudWFsX3NlZWQoc2VlZCksIGhlaWdodD03NjgsIHdpZHRoPTEzNDQpLmltYWdlc1swXQogICAgICAgICAgICBvdXQgPSBXIC8gZiJ7bn1fbmV3c197c2VlZH0uanBnIjsgaW1nLnNhdmUob3V0LCBxdWFsaXR5PTkyKQogICAgICAgICAgICBwcmludChmIklNR19ET05FIHtvdXQubmFtZX0ge3RpbWUudGltZSgpIC0gdDouMGZ9IiwgZmx1c2g9VHJ1ZSkKICAgICAgICBleGNlcHQgRXhjZXB0aW9uIGFzIGU6CiAgICAgICAgICAgIHByaW50KGYiSU1HX0ZBSUwge259X3tzZWVkfSB7c3RyKGUpWzozMDBdfSIsIGZsdXNoPVRydWUpCicnJykKbG9nKCLwn46oIDIvMyBNYWtpbmcgdGhlIG5ld3MgcGhvdG9zICgyIHBlciBwcmVzZW50ZXIpLi4uIikKZW52ID0gZGljdChvcy5lbnZpcm9uLCBIRl9IVUJfRU5BQkxFX0hGX1RSQU5TRkVSPSIxIiwgSEZfSE9NRT1zdHIoVyAvICJoZiIpKQpwID0gc3VicHJvY2Vzcy5Qb3BlbihbcHksIHN0cihHRU4pLCBzdHIoVyksICIsIi5qb2luKFNSQyksIFBST01QVF0sIHN0ZG91dD1zdWJwcm9jZXNzLlBJUEUsIHN0ZGVycj1zdWJwcm9jZXNzLlNURE9VVCwgdGV4dD1UcnVlLCBlbnY9ZW52KQptYWRlLCB0YWlsID0gW10sIFtdCmZvciBsaW5lIGluIHAuc3Rkb3V0OgogICAgdGFpbCA9ICh0YWlsICsgW2xpbmUucnN0cmlwKCldKVstMjU6XQogICAgaWYgbGluZS5zdGFydHN3aXRoKCJNT0RFTF9SRUFEWSIpOgogICAgICAgIGxvZyhmIiAgIOKchSBtb2RlbCByZWFkeSBpbiB7bGluZS5zcGxpdCgpWzFdfSBzIikKICAgIGVsaWYgbGluZS5zdGFydHN3aXRoKCJJTUdfRE9ORSIpOgogICAgICAgIF8sIG5hbWUsIHMgPSBsaW5lLnNwbGl0KCkKICAgICAgICBtYWRlLmFwcGVuZChuYW1lKQogICAgICAgIHNoKFsiYXdzIiwgInMzIiwgImNwIiwgc3RyKFcgLyBuYW1lKSwgZiJzMzovL3tCfS97Sn0vcGhvdG9zL3tuYW1lfSIsICItLW9ubHktc2hvdy1lcnJvcnMiXSkKICAgICAgICBsb2coZiIgICDwn5a877iPIHtuYW1lfSAoe3N9IHMpIikKICAgIGVsaWYgbGluZS5zdGFydHN3aXRoKCJJTUdfRkFJTCIpOgogICAgICAgIGxvZygiICAg4pqg77iPICIgKyBsaW5lLnN0cmlwKClbOjMwMF0pCnAud2FpdCgpCmlmIG5vdCBtYWRlOgogICAgbG9nKCLinYwgbm8gcGhvdG9zLiBMYXN0IGxpbmVzOlxuIiArICJcbiIuam9pbih0YWlsKSkKICAgIGxvZygi4p2MIEpPQiBGQUlMRUQiKQogICAgc3lzLmV4aXQoMSkKCmxvZygi8J+Xgu+4jyAzLzMgT25lIHNoZWV0IHdpdGggYWxsIG9mIHRoZW0uLi4iKQpvcmRlciA9IFtmIntufV9uZXdzX3tzfS5qcGciIGZvciBuIGluIFNSQyBmb3IgcyBpbiAoMSwgMildCnRpbGVzID0gW10KZm9yIG5hbWUgaW4gb3JkZXI6CiAgICBzcmMgPSBXIC8gbmFtZSBpZiAoVyAvIG5hbWUpLmV4aXN0cygpIGVsc2UgTm9uZQogICAgdCA9IFcgLyBmInRfe25hbWV9IgogICAgbGFiZWwgPSBuYW1lLnJlcGxhY2UoIl9uZXdzXyIsICIgwrcgdmVyc2lvbiAiKS5yZXBsYWNlKCIuanBnIiwgIiIpCiAgICBpZiBzcmM6CiAgICAgICAgc2goWyJmZm1wZWciLCAiLXkiLCAiLWxvZ2xldmVsIiwgImVycm9yIiwgIi1pIiwgc3RyKHNyYyksICItdmYiLAogICAgICAgICAgICBmInNjYWxlPTY3MjozODQsZHJhd3RleHQ9Zm9udD0nRGVqYVZ1IFNhbnMnOnRleHQ9J3tsYWJlbH0nOmZvbnRzaXplPTI2OmZvbnRjb2xvcj13aGl0ZTpib3g9MTpib3hjb2xvcj1ibGFja0AwLjY6eD0xMjp5PTEyIiwgc3RyKHQpXSkKICAgIGVsc2U6CiAgICAgICAgc2goWyJmZm1wZWciLCAiLXkiLCAiLWxvZ2xldmVsIiwgImVycm9yIiwgIi1mIiwgImxhdmZpIiwgIi1pIiwgImNvbG9yPWM9Z3JheTpzPTY3MngzODQiLCAiLWZyYW1lczp2IiwgIjEiLCAiLXZmIiwKICAgICAgICAgICAgZiJkcmF3dGV4dD1mb250PSdEZWphVnUgU2Fucyc6dGV4dD0ne2xhYmVsfSAoZmFpbGVkKSc6Zm9udHNpemU9MjY6Zm9udGNvbG9yPXdoaXRlOng9MTI6eT0xMiIsIHN0cih0KV0pCiAgICB0aWxlcy5hcHBlbmQodCkKYXJncyA9IFtdCmZvciB0IGluIHRpbGVzOgogICAgYXJncyArPSBbIi1pIiwgc3RyKHQpXQpzaChbImZmbXBlZyIsICIteSIsICItbG9nbGV2ZWwiLCAiZXJyb3IiLCAqYXJncywgIi1maWx0ZXJfY29tcGxleCIsCiAgICAiIi5qb2luKGYiW3tpfTp2XSIgZm9yIGkgaW4gcmFuZ2UobGVuKHRpbGVzKSkpICsgZiJ4c3RhY2s9aW5wdXRzPXtsZW4odGlsZXMpfTpsYXlvdXQ9IiArCiAgICAifCIuam9pbihmInsoaSAlIDIpICogNjcyfV97KGkgLy8gMikgKiAzODR9IiBmb3IgaSBpbiByYW5nZShsZW4odGlsZXMpKSksICItcTp2IiwgIjMiLCBzdHIoVyAvICJhbGxfcHJlc2VudGVycy5qcGciKV0pCnNoKFsiYXdzIiwgInMzIiwgImNwIiwgc3RyKFcgLyAiYWxsX3ByZXNlbnRlcnMuanBnIiksIGYiczM6Ly97Qn0ve0p9L3Bob3Rvcy9hbGxfcHJlc2VudGVycy5qcGciLCAiLS1vbmx5LXNob3ctZXJyb3JzIl0pCmxvZyhmIuKchSBKT0IgRE9ORSB7bGVuKG1hZGUpfSBwaG90b3MiKQo=" | base64 -d | aws s3 cp - s3://$B/$J/presenters_run.py --only-show-errors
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
