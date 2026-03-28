#!/usr/bin/env python3
"""lempel_ziv - LZ77 compression implementation."""
import sys,struct
def compress(data,window=4096,lookahead=18):
    i=0;tokens=[]
    while i<len(data):
        best_len=0;best_dist=0
        start=max(0,i-window)
        for j in range(start,i):
            length=0
            while i+length<len(data) and length<lookahead and data[j+length]==data[i+length]:length+=1
            if length>best_len:best_len=length;best_dist=i-j
        if best_len>=3:tokens.append((best_dist,best_len));i+=best_len
        else:tokens.append((0,data[i] if isinstance(data,bytes) else ord(data[i])));i+=1
    return tokens
def decompress(tokens):
    result=bytearray()
    for token in tokens:
        if token[0]==0:result.append(token[1])
        else:
            dist,length=token
            start=len(result)-dist
            for i in range(length):result.append(result[start+i])
    return bytes(result)
if __name__=="__main__":
    if len(sys.argv)<2:print("Usage: lempel_ziv.py <compress|test> [file]");sys.exit(1)
    if sys.argv[1]=="test":
        data=b"abracadabra abracadabra";tokens=compress(data)
        print(f"Original: {len(data)} bytes");print(f"Tokens: {len(tokens)}")
        dec=decompress(tokens);print(f"Match: {data==dec}")
    elif sys.argv[1]=="compress":
        data=open(sys.argv[2],"rb").read();tokens=compress(data)
        print(f"{len(data)} → {len(tokens)} tokens ({len(tokens)*3/len(data)*100:.1f}%)")
