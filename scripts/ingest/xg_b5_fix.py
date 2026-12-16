"""批次五：其餘僅餘殘字的篇目，據虛閣網補全。"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import xg_lib as L, xuges
D = L.Data()
# 古籍序跋：《魏子》序（本庫僅 8 字）
t, ps, notes = L.fetch_item('gjxb', ['14.htm'])
w = D.by['buyi-guji-011']
D.write_text(w, L.para_html([L.conv(p) for p in ps]))
w['source'] = L.src('gjxb', '14.htm', '維基文庫僅錄殘字，據虛閣網補全')
D.save(); print('魏子序', len(''.join(ps)))
