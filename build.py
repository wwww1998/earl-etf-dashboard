# -*- coding: utf-8 -*-
"""
把 template.html + echarts.min.js + data.js 打包成一个自包含的 index.html。

为什么需要这一步：预览器 / 部分静态服务器只会加载 index.html 本身，
同目录的 data.js、echarts.min.js 不会一起带上，页面会报「未加载到数据」。
打包成单文件后，file:// 双击、预览器、任意静态目录都能正常打开。
"""
import os, datetime as dt

BASE = os.path.dirname(os.path.abspath(__file__))
p = lambda f: os.path.join(BASE, f)

ECHARTS_TAG = "<!--ECHARTS_HERE-->"
DATA_ANCHOR = "<!--DATA_HERE-->"


def read(f):
    with open(p(f), encoding="utf-8") as fh:
        return fh.read()


def main():
    tpl = read("template.html")
    ec = read("echarts.min.js")
    data = read("data.js")

    if ECHARTS_TAG not in tpl:
        raise SystemExit("template.html 中找不到 echarts 引用标签")
    if DATA_ANCHOR not in tpl:
        raise SystemExit("template.html 中找不到数据锚点")

    out = tpl.replace(ECHARTS_TAG, "<script>\n/* ECharts 5.5.1 (inlined) */\n" + ec + "\n</script>")
    out = out.replace(DATA_ANCHOR, "<script>\n/* 指标数据 (inlined) */\n" + data + "\n</script>\n\n")

    # 🔧 2026-12-08 提速：构建戳改用 **data.json 的 updated**，不用墙钟时间。
    #    原因：墙钟戳让 index.html 每次构建的字节都不同 ⇒ GitHub Pages 每轮都要重传 3.4MB
    #    （实测这一段 40~60s，占整轮四分之一）；而 data.json 的 updated 在 fetch_data 里已改成
    #    「内容逐字段没变就沿用旧值」，所以拿它做戳 ⇒ 页面没变时 index.html blob 完全一致，
    #    _gh_deploy 直接判 [同] 跳过上传。要查"什么时候打的包"，看部署 commit 与 version.txt。
    #    兜底：data.json 缺失或读不出 updated 时，退回墙钟戳（保持原行为）。
    try:
        import json as _json
        with open(p("data.json"), encoding="utf-8") as _fh:
            stamp = str((_json.load(_fh) or {}).get("updated") or "") or \
                    dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    except Exception:
        stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    out = out.replace("</head>", f"<!-- 自包含单文件，打包于 {stamp} -->\n</head>")
    out = out.replace("<!--BUILD-->", "")

    with open(p("index.html"), "w", encoding="utf-8") as fh:
        fh.write(out)
    print(f"已生成自包含 index.html  {os.path.getsize(p('index.html'))//1024} KB  ({stamp})")

    # version.txt：几十字节的版本探针。
    # 线上页面先拉它做比对，版本一致就完全不必再下 data.json
    # （跨境链路实测 data.json 需 25~107s；本地/局域网则是毫秒级）。内容 = data.json 的 updated。
    try:
        import json
        with open(p("data.json"), encoding="utf-8") as fh:
            ver = str((json.load(fh) or {}).get("updated") or stamp)
        with open(p("version.txt"), "w", encoding="utf-8") as fh:
            fh.write(ver)
        print(f"已写 version.txt  {ver}")
    except Exception as e:
        print("version.txt 写入失败：", e)


if __name__ == "__main__":
    main()
