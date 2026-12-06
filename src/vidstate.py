import sys, struct
from lag_report import lz4_block
p=sys.argv[1]
d=open(p,'rb').read(); v,u,c=struct.unpack('<III',d[8:20]); d=lz4_block(d[20:20+c])
i=d.find(bytes.fromhex('e62f01e3d62fc62f')); b=i-(0x8CB11A3C-0x8C000000)
r=lambda a,n=1: d[b+a-0x8C000000:b+a-0x8C000000+n]
print('patch@8CB28F18', r(0x8CB28F18,6).hex())
print('FE00..02', r(0x8CE4FE00,3).hex(), 'FDB8', r(0x8CE4FDB8,1).hex(), '17810', r(0x8CE17810,12).hex(), '55033', r(0x8CE55033,1).hex(), '17E84..87', r(0x8CE17E84,4).hex())
h=d.find(struct.pack('<I',0x17FD11DB)); R=lambda o: struct.unpack('<I',d[h+o:h+o+4])[0]
print('FB_R_CTRL %08X FB_R_SIZE %08X SPG_CONTROL %08X VO_CONTROL %08X SPG_LOAD %08X' % (R(0x44),R(0x5C),R(0xD0),R(0xE8),R(0xD8)))
print('frames', struct.unpack('<H', r(0x8CE4FDF4,2))[0])
