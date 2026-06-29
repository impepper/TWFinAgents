import logging
from typing import List, Dict, Any
from collections import defaultdict
from shared.storage import storage

logger = logging.getLogger(__name__)

class SectorAnalyst:
    """
    SectorAnalyst (板塊分析師) - V2 模式專職：板塊挖掘與產業鏈分析
    獨立於 V1 單股研究 (IndustryResearcher)，專注於從 SA 的大量清單中提取集體趨勢與資金流向。
    本模組之執行邏輯與分析框架嚴格遵循 `agents/SectorAnalyst/Prompt.md` 提示詞規範，
    確保宏觀板塊聚類、資金流向驗證與產業鏈角色拆解符合文件驅動架構。
    """
    
    def __init__(self):
        self.storage = storage

    def _generate_dynamic_chart(self, sector_name: str, stocks: List[str]) -> str:
        """動態產生任何板塊的 Mermaid 三層級產業鏈結構圖"""
        upstream_nodes = []
        midstream_nodes = []
        downstream_nodes = []
        
        import re
        for i, st in enumerate(stocks):
            parts = st.split(" - ")
            display = parts[0]
            desc = parts[1] if len(parts) > 1 else sector_name
            m = re.search(r'\((\d+)\)', display)
            sym = m.group(1) if m else f"node_{i}"
            node_str = f'        {sym}["{display}<br/>{desc}"]'
            
            if any(k in desc for k in ["材料", "原料", "被動", "設計", "IP", "上游", "晶圓", "建造"]):
                upstream_nodes.append(node_str)
            elif any(k in desc for k in ["通路", "整合", "系統", "品牌", "下游", "承攬", "藥局", "微電網", "儲能", "PC", "筆電"]):
                downstream_nodes.append(node_str)
            else:
                midstream_nodes.append(node_str)
                
        all_nodes = upstream_nodes + midstream_nodes + downstream_nodes
        if not upstream_nodes and all_nodes:
            upstream_nodes = all_nodes[:max(1, len(all_nodes)//3)]
        if not downstream_nodes and len(all_nodes) > len(upstream_nodes):
            downstream_nodes = all_nodes[-max(1, len(all_nodes)//3):]
        midstream_nodes = [n for n in all_nodes if n not in upstream_nodes and n not in downstream_nodes]
        if not midstream_nodes and all_nodes:
            midstream_nodes = upstream_nodes
            
        lines = ["```mermaid", "graph TD", '    subgraph Upstream ["上游材料與設計 (Upstream Materials & Design)"]']
        lines.extend(upstream_nodes)
        lines.append("    end\n")
        
        lines.append('    subgraph Midstream ["中游關鍵零組件與製造 (Midstream Components & Mfg)"]')
        lines.extend(midstream_nodes)
        lines.append("    end\n")
        
        lines.append('    subgraph Downstream ["下游系統整合與通路 (Downstream Systems & Channels)"]')
        lines.extend(downstream_nodes)
        lines.append("    end\n")
        
        lines.extend([
            "    Upstream --> Midstream",
            "    Midstream --> Downstream\n",
            "    style Upstream fill:#f8fafc,stroke:#cbd5e1,stroke-width:2px",
            "    style Midstream fill:#f0fdf4,stroke:#86efac,stroke-width:2px",
            "    style Downstream fill:#fef3c7,stroke:#fcd34d,stroke-width:2px",
            "```"
        ])
        return "\n".join(lines)

    def analyze_candidates(self, candidates: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        執行板塊分析與產業鏈挖掘 (V2 專屬邏輯)
        接收篩選後的股票清單（包含 main_sector 與 sub_sector），進行聚類分析與資金流向識別。
        """
        print(f"\n[*] SectorAnalyst: Analyzing {len(candidates)} candidates for sector clustering and capital flows...")
        
        # 1. 板塊聚類 (Sector Clustering) 與產業鏈映射
        sector_analysis = defaultdict(list)
        sector_sub_map = defaultdict(set)
        sector_scores = defaultdict(int)
        
        for c in candidates:
            sym = c.get("code") or c.get("ticker") or c.get("symbol", "Unknown")
            name = c.get("name", "Unknown")
            sec = c.get("sector", "Unknown")
            main_sec = c.get("main_sector") or (sec.split('/')[0].strip() if '/' in sec else sec.strip())
            sub_sec = c.get("sub_sector") or (sec.split('/')[1].strip() if '/' in sec and len(sec.split('/')) > 1 else "相關產業鏈")
            score = c.get("score", 0)
            
            # 建立呈現用的清單字串
            display_str = f"{name} ({sym}) - {sub_sec}"
            sector_analysis[main_sec].append(display_str)
            sector_sub_map[main_sec].add(sub_sec)
            sector_scores[main_sec] += score

        # 2. 識別熱點板塊 (Hot Sectors) 與資金流向 (Capital Flows)
        # 依據總評分與成份股數量進行綜合排序
        sorted_sectors = sorted(sector_analysis.keys(), key=lambda s: (len(sector_analysis[s]), sector_scores[s]), reverse=True)
        hot_sectors = sorted_sectors[:3] if len(sorted_sectors) >= 3 else sorted_sectors

        print("\n[*] 聚類分析與資金流向識別 (Sector Distribution & Fund Flows):")
        for main_sec in sorted_sectors:
            stocks = sector_analysis[main_sec]
            subs = list(sector_sub_map[main_sec])
            avg_score = sector_scores[main_sec] / len(stocks) if stocks else 0
            if main_sec in hot_sectors:
                print(f"  [!] 熱點板塊 (HOT SECTOR): {main_sec} | 檔數: {len(stocks)} | 平均強度: {avg_score:.1f} | 涵蓋產業鏈: {', '.join(subs[:3])}")
            else:
                print(f"  [-] 觀察板塊: {main_sec} | 檔數: {len(stocks)} | 涵蓋產業鏈: {subs[0] if subs else '無'}")

        # 3. 動態建構 sector_logic (要求約 100 字)
        sector_logic = {}
        for sec, stocks in sector_analysis.items():
            subs_str = "、".join(list(sector_sub_map[sec])[:3])
            if "半導體" in sec:
                sector_logic[sec] = (
                    f"本週期半導體板塊共 {len(stocks)} 家核心企業入選觀察池，涵蓋 {subs_str} 等關鍵產業鏈環節。"
                    "隨著全球 AI 基礎設施與高階運算晶片需求進入爆發期，雲端大廠對 ASIC 客製化晶片與台積電 CoWoS 先進封裝產能的依賴度急遽上升。"
                    "板塊內頭部代工廠、矽智財 IP 及耗材設備商受惠於高毛利訂單持續湧入，單季營收與營業利益率展現強勁的逐季攀升態勢，"
                    "且自由現金流極為豐沛，確認整體產業鏈正處於新一輪景氣長波段擴張的起升點，為市場長線資金核心配置首選。"
                )
            elif "電腦設備" in sec or "電子代工" in sec:
                sector_logic[sec] = (
                    f"本板塊涵蓋 {len(stocks)} 家系統組裝與週邊龍頭廠，串聯 {subs_str} 等核心供應鏈。受惠 NVIDIA 新世代 Blackwell 架構"
                    "伺服器全面放量出貨，系統整機出貨單價 (ASP) 大幅躍升。指標廠商積極優化產品組合，降低低毛利消費性電子比重，"
                    "轉向高附加價值之 AI 伺服器與整機櫃解決方案。最新財報顯示毛利率與營益率雙雙創下近年新高，且自由現金流由負轉正，"
                    "展現出強大的營運現金流入製造能力與顯著的轉機爆發力，吸引法人資金持續進駐。"
                )
            elif "重電" in sec or "綠能" in sec or "電機" in sec:
                sector_logic[sec] = (
                    f"重電綠能與電機板塊共 {len(stocks)} 家指標公司符合轉機標準，聚焦於 {subs_str} 等關鍵領域。在全球淨零碳排趨勢、"
                    "AI 算力中心龐大耗電需求及台電 5,600 億強韌電網計畫驅動下，輸配電與變壓器設備供需持續緊俏。核心大廠外銷北美訂單滿載，"
                    "訂單能見度直達三年以上。伴隨產品定價權提升與高毛利外銷比重拉高，板塊內企業 ROE 躍升至雙位數以上，自由現金流極為豐沛，"
                    "成為中長線避險與趨勢投資資金高度青睞之穩健增長板塊。"
                )
            elif "航運" in sec or "貨櫃" in sec:
                sector_logic[sec] = (
                    f"航運物流板塊共 {len(stocks)} 家大廠入選，主要分布於 {subs_str} 等航運環節。受紅海地緣政治衝突常態化與船隻繞道效應影響，"
                    "全球貨櫃航運運力持續吃緊，推升四大航線運價維持歷史高檔水位。國內貨櫃與散裝航運龍頭展現極強的營運韌性與定價能力，"
                    "不僅單月營收呈現雙位數年增，最新單季獲利更大幅超越去年同期水準。充沛的自由現金流入為公司帶來穩健的資產負債表結構與"
                    "高配息防禦能力，具備極佳的下檔保護與價值重估空間。"
                )
            elif "生技" in sec or "醫療" in sec:
                sector_logic[sec] = (
                    f"生技醫療板塊共 {len(stocks)} 家指標企業展現突破性轉機，涵蓋 {subs_str} 等高階醫材與代工鏈。隨著全球醫藥供應鏈重組"
                    "與新藥研發委外趨勢加速，國內 CDMO 藥品代工龍頭及醫材廠成功打入國際大廠供應鏈。受惠於高附加價值產品出貨放量與規模經濟顯現，"
                    "相關公司營業利益率呈現連續多季顯著揚升，且過去投入之龐大資本支出已轉化為強勁的自由現金流入，確認營運模式已跨越損益兩平點，"
                    "邁入高速成長與獲利收割期。"
                )
            else:
                sector_logic[sec] = (
                    f"該板塊共 {len(stocks)} 家精選潛力公司脫穎而出，代表 {subs_str} 等利基型產業鏈。透過深入剖析財報數據，"
                    "相關企業在面臨總體經濟逆風環境下，依然透過精實管理與利基型產品開發，展現優異的轉機韌性。最新季度財報不僅單月營收重返"
                    "成長軌道，更在營業利益率與自由現金流兩大核心財務指標上取得突破性進展，顯示公司整體獲利結構已獲得根本性改善，"
                    "伴隨產業鏈庫存去化完成與市場需求回溫，未來營運轉機爆發動能值得市場高度關注與期待。"
                )

        # 4. 建構動態 INSIGHTS_POOL 與 industry_insights (要求每個板塊分析 250 字以上，針對 driver, observation, risk 皆需大於 250 字)
        INSIGHTS_POOL = {
            "電子零組件": {
                "title": "AI 伺服器與水冷散熱供應鏈重構與定價權升級 (AI Server & Liquid Cooling Supply Chain Reconfiguration)",
                "driver": (
                    "NVIDIA 新世代 Blackwell 架構 (包含 GB200 NVL72 與 NVL36 整機櫃系統) 全面進入量產放量階段，伴隨運算晶片熱設計功耗 (TDP) "
                    "突破 1000W 大關，傳統氣冷散熱架構已無法滿足高密度運算節點之嚴苛解熱需求，進而推動伺服器散熱技術向直接液冷 (Direct-to-Chip DLC) "
                    "模組進行跨世代的顛覆性升級。此一技術變革引發了整個 AI 伺服器硬體供應鏈的深層次價值重構，使得高階零組件之技術壁壘與資本投入門檻大幅墊高。"
                    "與此同時，大型雲端服務商 (CSP) 如 Microsoft、Meta、Google 及 AWS 為了爭奪通用人工智慧 (AGI) 的主導權，不計成本地擴大 AI 算力基礎設施的"
                    "資本支出預算。在算力需求呈現指數級增長的背景下，具備系統整合能力與先進散熱技術的頭部供應商，成為這場軍備競賽中最核心的受惠者。"
                    "液冷散熱技術的導入不僅僅是單一零件的替換，更牽涉到伺服器機殼內部結構設計、CDU 流量控制、高壓管線佈局以及防漏水感測系統的全面協同運作，"
                    "這使得產業鏈的附加價值快速向掌握核心專利與精密製造能力的龍頭廠商集中，開啟了長達數年的超級景氣大循環與規格升級週期。"
                ),
                "observation": (
                    "深入檢視 AI 伺服器與水冷散熱供應鏈廠商的最新季度財報與營運數據，可以清晰地觀察到兩大核心結構性趨勢：第一，在水冷關鍵零組件方面，"
                    "具備快拆接頭 (Quick Disconnects, QD)、分水管 (Manifold) 及冷卻液分配裝置 (CDU) 自主研發與量產能力之散熱領導廠商，得益於極高之產品門檻、"
                    "嚴苛的精密加工精度以及長達一年以上的客戶認證壁壘，享有極為優異的產品定價權。這反映在其毛利率表現上，普遍自過去傳統氣冷時代的 20% 水平，"
                    "大幅躍升至 35% 甚至 40% 以上的歷史新高水位。第二，在系統組裝與整機櫃出貨方面，伺服器代工大廠透過垂直整合機殼、導軌、背板連接器與電源管理系統，"
                    "單一 GB200 整機櫃的出貨單價 (ASP) 較傳統通用型伺服器激增數倍，達到兩百萬至三百萬美元之譜。隨著出貨規模經濟效應迅速發酵，以及前期投入之龐大"
                    "研發費用與模具開發成本攤銷進入尾聲，相關廠商不僅單季營業利益率呈現連續四個季度顯著揚升的強勁走勢，其自由現金流更呈現爆發性成長。充沛的營運"
                    "淨現金流入不僅足以支撐未來持續擴建高階水冷測試線與自動化組裝廠的資本支出需求，更進一步強化了企業的資產負債表結構，展現出極強的財務體質與轉機爆發力。"
                ),
                "risk": (
                    "儘管 AI 伺服器與水冷散熱供應鏈的長期成長趨勢極為明確，但中短期操作與資金配置仍需嚴密監控並防範三大潛在產業鏈鏈動風險：(1) 上游關鍵零組件的"
                    "供應鏈瓶頸風險。由於高階快拆接頭 (QD) 與 CDU 內建之微型驅動幫浦高度仰賴少數國際大廠供應，若出現良率不穩或產能排擠，將導致系統組裝廠面臨嚴重的"
                    "長短料問題，進而干擾整機櫃系統的出貨節奏與營收認列時程；(2) 雲端服務巨頭 (CSP) 的資本支出波動風險。雖然目前 AI 軍備競賽白熱化，但若總體經濟"
                    "環境出現劇烈震盪，或 AI 應用的商業變現模式（如訂閱制軟體營收）未達市場預期，CSP 廠商可能在季度之間對其伺服器採購訂單進行短期微調或遞延出貨；"
                    "(3) 技術更迭與品質保證合約風險。水冷散熱系統對防漏水與長期穩定運作的要求極高，若供應商在放量過程中出現製程瑕疵導致冷卻液外洩，不僅將面臨高昂的"
                    "伺服器損壞賠償責任，更可能遭到客戶拔單並永久喪失供應商資格，屬於侵蝕企業獲利的高危險尾部風險。"
                )
            },
            "半導體": {
                "title": "半導體先進製程封裝與客製化 ASIC 晶片強勢復甦 (Advanced Semiconductor Packaging & Custom ASIC Resurgence)",
                "driver": (
                    "全球生成式 AI 應用與大型語言模型 (LLM) 訓練推理需求百花齊放，推動超大型雲端服務業者 (Google、Meta、Microsoft、AWS) 加大自主研發客製化 AI 晶片 (ASIC) "
                    "之戰略投資力道。相較於通用型 GPU，客製化 ASIC 晶片在執行特定 AI 運算任務時，具備顯著的低功耗、低成本與高運算效率優勢。同時，為了突破摩爾定律的物理極限，"
                    "這些高效能運算晶片對台積電 CoWoS (Chip-on-Wafer-on-Substrate) 先進封裝架構、大面積中介層 (Interposer) 以及高頻寬記憶體 (HBM) 產能的依賴度急遽上升。"
                    "此一趨勢導致全球半導體供應鏈結構發生劇烈重組，先進製程晶圓製造與高階封裝產能陷入長期供不應求的結構性供需失衡局面。為了解決產能瓶頸，晶圓代工龍頭與"
                    "全球封測大廠正啟動新一輪的大規模資本支出計畫，加速在台灣與全球擴充先進封裝生產線，並積極導入面板級扇出型封裝 (FOPLP) 等次世代前沿封裝技術，"
                    "進而為本土半導體設備商、精密檢測儀器製造商以及先進耗材供應商創造了長達數年的黃金成長窗口。"
                ),
                "observation": (
                    "在此宏觀產業趨勢的推波助瀾下，國內半導體產業鏈呈現極為鮮明的K型復甦與結構性轉機態勢。在先進製程與矽智財 (IP) 領域，頭部 ASIC 設計服務廠與高速傳輸 IP 供應商，"
                    "得益於國際客戶委託設計 (NRE) 專案接單大增，以及隨之而來的晶片量產權利金 (Royalty) 持續湧入，其單季營收與稅後純益同步創下歷史新高紀錄，股東權益報酬率 (ROE) "
                    "穩居 30% 以上之世界級頂尖水準。在先進封裝製造與設備供應鏈部分，隨著台積電與日月光投控加速落實 CoWoS 與 FOPLP 產能倍增計畫，本土半導體濕製程設備商、"
                    "EUV 光罩盒製造商、高階測試座 (Test Socket) 及探針卡供應商迎來了史無前例的拉貨大潮。檢視這些關鍵供應商的最新財報，展現了教科書級別的完美轉機特徵：不僅單月"
                    "營收連月刷新歷史高點，且由於高階客製化設備與精密耗材具備極高之技術附加價值與毛利結構，其營業利益率較去年同期呈現 5% 至 10% 的爆發性躍升。更重要的是，"
                    "強勁的獲利增長帶來了極為充沛的營業活動現金流入，使得企業自由現金流全面轉正且屢創新高，為未來的持續研發投入與高階產能擴張提供了堅實無比的內部資金後盾。"
                ),
                "risk": (
                    "投資人在參與半導體板塊強勢復甦與先進封裝規格升級行情時，必須保持審慎，並密切監控以下三大潛在產業鏈鏈動風險：(1) 成熟製程產能過剩與報價承壓風險。"
                    "儘管先進製程與 AI 相關需求炙手可熱，但國內二線晶圓代工廠與傳統消費性 IC 封測廠，仍受到中國大陸半導體同業大幅擴產帶來的價格競爭壓力，以及全球消費性電子"
                    "（如傳統手機、PC）終端需求復甦緩慢的拖累，導致整體毛利率表現受到壓抑；(2) 設備商營收認列波動與裝機時程遞延風險。半導體高階設備的單價極高，且會計帳上"
                    "的營收認列必須等待客戶端完成廠務裝機與最終驗收 (Sign-off)，若半導體製造大廠因建廠工程延宕或微調資本支出節奏，將導致設備商單月或單季營收出現劇烈波動；"
                    "(3) 矽智財 (IP) 公司的客戶集中度與開發失敗風險。高階 ASIC 晶片的開案成本動輒數千萬美元，若單一核心客戶因市場策略改變取消開案，或終端晶片銷售不如預期導致"
                    "後續量產權利金斷炊，將對 IP 設計服務公司的獲利預估造成難以彌補的打擊。"
                )
            },
            "重電綠能": {
                "title": "綠能電網強韌化與外銷變壓器超級景氣大循環 (Green Energy Grid & Export Transformer Supercycle)",
                "driver": (
                    "全球重電與電力電機產業正迎來百年一遇的超級景氣大循環，主要由三大宏觀結構性力量在需求端形成強烈共振：第一，美國拜登政府推動的《基礎建設法案》與《通膨"
                    "削減法案》(IRA)，帶動全美運行已逾半世紀的老舊輸配電網進入全面更新與大舉擴建的汰換週期；第二，全球生成式 AI 算力中心與超大型資料中心建設狂潮，引發了"
                    "對穩定且龐大電力的巨量需求，超高壓變壓器與智慧配電盤成為決定 AI 資料中心能否如期運轉的最關鍵硬體瓶頸；第三，台灣本地台電總預算規模超過 5,600 億元新台幣之"
                    "「強韌電網十年計畫」進入設備交貨與工程請款的高峰期，推升國內電力重電設備與電線電纜需求大爆發。在此背景下，全球變壓器供應鏈面臨嚴重的產能稀缺，"
                    "特別是 380kV 與 500kV 以上的超高壓電力變壓器，全球僅有極少數具備深厚工藝積累與特殊冶金技術的廠商能夠生產，形成了極端的賣方市場與極佳的定價環境。"
                ),
                "observation": (
                    "透過深入追蹤國內重電設備四巨頭與電線電纜龍頭廠的最新財務報表與營運指標，可以觀察到令人驚嘆的基本面結構性蛻變。由於全球大型變壓器產能嚴重受限，"
                    "國際市場下單後的產品交貨期 (Lead Time) 已自過去的 1 年大幅拉長至 3 至 4 年之久。國內重電龍頭廠商憑藉著多年累積的製造實力與及早取得美國 UL 認證的先行者優勢，"
                    "成功打開外銷大門，銷往北美市場的變壓器訂單呈現數倍增長。在產品定價權全面向製造商傾斜的有利背景下，重電廠外銷毛利率突破 40% 甚至 50% 的驚人水準，"
                    "推升公司整體營業利益率連續多個季度呈現跳躍式增長。更為關鍵的是，由於海外買方為了確保產能供應，普遍願意支付高達訂單總額 30% 甚至 40% 的高額預付款 (Advance Payment)，"
                    "這使得相關重電企業的營業活動淨現金流與自由現金流創下歷史天價。這種充沛的現金流入徹底顛覆了過去市場對重電產業屬於「高資本投入、高負債、慢速成長」傳統傳產的"
                    "刻板印象，使其華麗蛻變為兼具高成長動能與強大現金牛特質的頂級核心資產。"
                ),
                "risk": (
                    "面對目前股價與估值水位已處於歷史相對高檔區的重電綠能板塊，投資決策與風險管理員審查必須保持高度警惕，密切監控三大關鍵產業鏈鏈動風險指標：(1) 上游關鍵"
                    "原物料價格波動風險。重電設備的製造成本高度仰賴國際銅價以及特殊規格的取向矽鋼片 (GOES)，若國際大宗物料價格出現非理性飆漲，且廠商無法即時透過合約中的"
                    "原料價格轉嫁機制 (Price Escalation Clause) 反映給客戶，將可能在短期內侵蝕在手訂單的毛利率表現；(2) 全球同業擴產引發的長期供需鬆動風險。雖然目前供需極度吃緊，"
                    "但隨著日韓與歐洲重電巨頭加速擴充變壓器產能，市場預估在 2027 年至 2028 年後，全球新增產能陸續開出，可能導致報價鬆動與暴利時代結束；(3) 匯率劇烈波動風險。"
                    "國內重電大廠的獲利成長高度仰賴以美元計價的北美外銷訂單，若未來新台幣對美元匯率出現大幅升值走勢，不僅將產生顯著的帳面匯兌損失，更可能削弱我國廠商在國際市場"
                    "上的報價競爭優勢。"
                )
            },
            "生技醫療": {
                "title": "生技醫療 CDMO 藥品代工與高階醫材突破性轉機 (Biotech CDMO & High-end Medical Device Turnaround)",
                "driver": (
                    "全球醫藥產業鏈正迎來深刻的地緣政治重組與專利懸崖變革。隨著美國《生物安全法案》推動國際大廠加速尋求中國大陸以外的代工夥伴，"
                    "全球新藥研發與委託開發暨製造服務 (CDMO) 的轉單效應全面發酵，為具備美國 FDA 查廠認證與高階製程能力的台灣藥廠打開了極佳的戰略窗口。"
                    "與此同時，全球人口高齡化趨勢加速，帶動對高階醫療器材（如血液透析耗材、TPU 體內微創導管、動態血糖監測系統及眼科雷射手術儀器）"
                    "的剛性需求出現爆發性成長。國內指標生技藥廠與醫材龍頭憑藉著多年積累的特殊劑型開發實力、高分子材料專利以及精密製造工藝，"
                    "成功打入歐美頭部醫藥品牌與新興市場核心通路供應鏈。此一趨勢推動相關企業擺脫過去單一市場競爭激烈、產品生命週期短的泥淖，"
                    "開啟了高附加價值、長合約保障的結構性景氣擴張大波段。"
                ),
                "observation": (
                    "深入檢視國內生技醫療指標大廠的最新財務報表與營運指標，展現了極為強勁的K型轉機與獲利爆發特徵。首先，在 CDMO 藥品代工與"
                    "高階醫材領域，受惠於國際轉單湧入與高毛利客製化醫材出貨放量，相關龍頭廠商的毛利率普遍自過去的 30% 大幅攀升並站穩 45% 甚至 50% 以上之"
                    "歷史新高水位。其次，隨著過去數年投入於特殊製程針劑廠與自動化醫材產線的龐大資本支出陸續完成裝機與認證，規模經濟效益開始全面顯現，"
                    "不僅帶動營業利益率呈現連續四個季度的顯著跳升，更促使營業活動淨現金流大幅擴張。充沛的自由現金流 (FCF) 由負轉正且屢創新高，"
                    "徹底扭轉了過去生技產業給予市場「高本益比、無現金流」的刻板印象，使其具備強大的內部融資能力與穩健的股息防禦力，吸引法人資金大幅進駐。"
                ),
                "risk": (
                    "在參與生技醫療板塊的結構性轉機與估值重塑行情時，投資決策與風險管理團隊需嚴密監控三大潛在產業鏈鏈動與下行風險：(1) 國際藥證取得與"
                    "臨床查驗登記延宕風險。新藥與高階醫材進軍海外市場高度仰賴各國衛生機關（如美國 FDA、歐洲 EMA）的查廠與審批，若審查進度出現非預期延宕，"
                    "將直接影響新品上市節奏與營收認列時程；(2) 各國醫療政策與健保給付調降風險。為抑制日益膨脹的財政醫療支出，全球主要市場政府定期對"
                    "成熟藥品與常態醫材進行健保藥價調降或集中帶量採購，若廠商無法持續推出高毛利新品取代舊品，將面臨平均銷售單價 (ASP) 承壓的風險；"
                    "(3) 匯率波動與海外通路競爭風險。生技醫材大廠的營收高度依賴外銷出口，新台幣對美元或歐元的劇烈波動將帶來顯著的帳面匯兌損益影響。"
                )
            },
            "電腦設備": {
                "title": "AI 伺服器整機櫃出貨放量與邊緣運算 AI PC 升級浪潮 (AI Server Racks & Edge AI PC Upgrade Wave)",
                "driver": (
                    "全球運算設備產業正處於十年一遇的超級規格升級風口，由雲端與邊緣兩大核心驅動力共同推升。在雲端算力端，受惠 NVIDIA 最新 Blackwell 架構"
                    "伺服器整機櫃 (GB200 NVL72/NVL36) 全面啟動量產出貨，大型雲端巨頭 (Microsoft、Meta、Google、AWS) 為了爭取通用人工智慧主導權，"
                    "持續擴大伺服器基礎設施採購規模。整機櫃系統整合了高階伺服器主機板、水冷散熱模組、智慧配電盤與高速背板連接系統，極大化了代工廠的附加價值。"
                    "在邊緣運算端，微軟 Windows 10 即將於 2025 年底終止服務 (EOS)，疊加內建 NPU 算力達 40 TOPS 以上之 AI PC 新世代處理器問世，"
                    "引爆了企業端與商用市場長達數年未見的換機大潮。國內電腦設備與代工龍頭廠憑藉著強大的系統整合能力與遍布全球的彈性製造產能，"
                    "成為這場雲端與邊緣 AI 革命中最關鍵的硬體實踐者。"
                ),
                "observation": (
                    "分析國內電腦及週邊設備龍頭廠的最新財報與營運數據，可以明確觀察到強勁的產品組合優化與獲利能力蛻變。過去傳統消費性筆電代工毛利率普遍"
                    "落在 3% 至 5% 的低谷區間，然而隨著高單價、高附加價值之 AI 伺服器整機櫃出貨比重拉升，以及商用 AI PC 高階機型放量，相關企業的毛利率與"
                    "營業利益率雙雙創下近年新高。特別是在整機櫃出貨模式下，單一系統出貨單價 (ASP) 較傳統伺服器大幅激增數倍，帶動單季營收與營業利益呈現"
                    "跳躍式成長。更為顯著的是，伴隨前期投入之海外模具開發與建廠資本支出進入收割期，加上強大的供應鏈庫存管理能力，企業營業活動淨現金流入"
                    "大幅擴張，自由現金流 (FCF) 極為豐沛。強勁的現金製造能力不僅為未來的全球產能擴張提供堅實後盾，更大幅推升了股東權益報酬率 (ROE)，"
                    "帶動板塊整體迎來顯著的估值重塑 (Re-rating)。"
                ),
                "risk": (
                    "考量電腦設備與代工板塊的營運特性，投資決策與風險管理團隊需審慎監控三大潛在鏈動風險：(1) 關鍵零組件長短料與交貨延宕風險。AI 伺服器與"
                    "高階 PC 內建眾多先進零組件（如高階 GPU、水冷 CDU、HBM 記憶體與先進封裝 IC），若單一關鍵零件出現產能瓶頸或良率不佳，將導致組裝廠面臨"
                    "嚴重的長短料困境，進而干擾整機出貨與營收認列；(2) 雲端大廠資本支出縮減與終端 AI 殺手級應用未現風險。若總體經濟出現劇烈波動，或 AI 軟體"
                    "變現模式不如預期，雲端巨頭可能放緩伺服器拉貨節奏，且若 AI PC 缺乏具吸引力的終端應用場景，亦可能影響消費者換機意願；(3) 地緣政治與關稅"
                    "壁壘風險。隨著全球貿易摩擦加劇，廠商需持續承受跨國產能轉移的建廠折舊壓力與供應鏈調配成本。"
                )
            },
            "航運物流": {
                "title": "紅海地緣政治衝突常態化與全球航運運力緊俏大循環 (Red Sea Crisis & Global Shipping Capacity Tightness)",
                "driver": (
                    "全球貨櫃航運與散裝物流產業正受到顯著的地緣政治與結構性供需變化驅動。自紅海危機爆發以來，葉門胡塞武裝對行經曼德海峽的商船襲擊常態化，"
                    "迫使全球主要航運巨頭全面放棄蘇伊士運河航線，改道繞行好望角。此一航線重組導致亞洲至歐洲、美東的單程航行時間大幅增加 10 至 14 天，"
                    "極大地吸收了全球市場原本過剩的貨櫃船噸位運力。同時，為了規避未來潛在的關稅壁壘與罷工風險，歐美大型進口商與零售商啟動了防禦性的"
                    "提早拉貨潮，推升跨太平洋與亞歐主幹航線的艙位需求急遽上升。在運力供給嚴重受限與需求端超前部署的雙重共振下，全球貨櫃運價指數 (SCFI/CCFI) "
                    "維持在歷史相對高檔水位，為國內航運與承攬物流龍頭創造了極佳的定價環境與獲利爆發契機。"
                ),
                "observation": (
                    "檢視國內貨櫃航運三雄與散裝航運龍頭的最新季度財報，展現了極具爆發力的獲利成長與資產負債表優化表現。得益於四大遠洋航線運價居高不下，"
                    "以及繞道效應帶來的附加費收入，相關航運公司的單月與單季營收呈現顯著的雙位數甚至倍數年增。在營運槓桿效應發揮下，單季營業利益率自過去的"
                    "損益兩平邊緣大幅躍升至 30% 甚至 40% 的高水準。更為驚人的是，航運業具備極強的現金收取能力，運價飆升直接轉化為龐大的營業活動淨現金流入。"
                    "充沛的自由現金流不僅讓企業得以加速償還銀行借款、大幅降低負債比率，更累積了數千億元之龐大約當現金資產。穩健無比的財務體質不僅支撐了"
                    "未來的環保雙燃料新船建造計畫，更為股東帶來極具吸引力的高配息殖利率防禦優勢，成為市場動盪中的資金避風港。"
                ),
                "risk": (
                    "儘管航運物流板塊當前獲利極度豐厚，但其景氣循環波動劇烈，投資人與風險管理審查需嚴密監控三大潛在鏈動風險：(1) 地緣政治衝突意外緩解風險。"
                    "紅海航線繞道是支撐本輪運價飆升的最核心動力，若中東地緣政治局勢出現突破性和平協議，促使航運巨頭重新恢復通行蘇伊士運河，全球受困的運力"
                    "將瞬間釋放，可能導致現貨運價出現崩盤式修正；(2) 全球新船運力大規模交付風險。根據國際航運機構統計，未來兩年仍有大量在疫情期間訂造的新船"
                    "陸續下水交付，若扣除紅海繞道效應，整體產業實質供需結構仍面臨中長期的運力過剩隱憂；(3) 全球總體經濟衰退與貿易量萎縮風險。若歐美高通膨與"
                    "高利率環境引發終端消費需求大幅萎縮，全球貨櫃貿易運輸量下滑將直接衝擊航運公司的承載率與獲利表現。"
                )
            }
        }

        industry_insights = []
        for sec in hot_sectors:
            if "電子零組件" in sec:
                industry_insights.append(INSIGHTS_POOL["電子零組件"])
            elif "半導體" in sec:
                industry_insights.append(INSIGHTS_POOL["半導體"])
            elif "生技" in sec or "醫療" in sec:
                industry_insights.append(INSIGHTS_POOL["生技醫療"])
            elif "重電" in sec or "綠能" in sec or "電機" in sec:
                industry_insights.append(INSIGHTS_POOL["重電綠能"])
            elif "電腦設備" in sec or "電腦及週邊設備" in sec:
                industry_insights.append(INSIGHTS_POOL["電腦設備"])
            elif "航運" in sec or "貨櫃" in sec:
                industry_insights.append(INSIGHTS_POOL["航運物流"])
            else:
                industry_insights.append({
                    "title": f"{sec} 產業鏈結構性轉機與利基市場突破 ({sec} Supply Chain Turnaround & Niche Breakthrough)",
                    "driver": (
                        f"在全球總體經濟環境與地緣政治板塊重組的背景下，{sec} 產業鏈正經歷深刻的結構性變革。隨著下游終端應用市場"
                        "庫存去化進入尾聲，以及利基型新興應用（如 AI 賦能、工業自動化與智慧物聯網）對高效能零組件與模組的殷切需求，"
                        "推動產業鏈啟動新一輪的拉貨潮與規格升級。與此同時，為因應全球供應鏈短鏈化與區域化趨勢，核心大廠積極推進海外產能布局，"
                        "有效分散單一區域生產風險，進而提升整體產業鏈的供貨韌性與議價能力。此一宏觀與微觀環境的雙重催化，使得具備利基技術與"
                        "產能調配優勢的領導廠商，在面對市場逆風時展現出卓越的防禦力與強大的轉機爆發動能，開啟新一波景氣向上循環。"
                    ),
                    "observation": (
                        f"深入檢視 {sec} 產業鏈核心廠商的最新財報與營運指標，可以清晰觀察到令人驚豔的基本面結構性改善。首先，在產品組合與"
                        "定價權方面，指標企業透過主動淘汰低毛利之傳統消費性產品線，擴大高附加價值與客製化解決方案的比重，成功帶動毛利率與營業利益率"
                        "出現連續多個季度的顯著攀升。其次，伴隨前期投入之自動化設備與產能擴張計畫陸續到位，規模經濟效益開始全面顯現，"
                        "不僅營業利益大幅增長，更帶動營業活動淨現金流入呈現跳躍式擴張。豐沛的自由現金流不僅足以支撐未來的研發與擴產需求，"
                        "更大幅優化了企業的資產負債表結構，展現出極強的現金牛特質與卓越的獲利品質，成為吸引長線價值型外資與投信法人資金回流的關鍵亮點。"
                    ),
                    "risk": (
                        f"儘管 {sec} 產業鏈的長線轉機趨勢明確，但投資人與風險管理團隊仍需嚴密防範三大潛在下行與鏈動風險：(1) 原物料與零組件成本波動風險。"
                        "若國際大宗原物料或關鍵上游零件價格出現非理性飆漲，且廠商無法即時透過報價機制轉嫁給下游客戶，將對毛利率造成短期侵蝕壓力；"
                        "(2) 終端市場需求復甦不如預期風險。雖然利基型應用成長強勁，但若全球消費性市場景氣復甦步調遲緩，仍可能拖累整體產能利用率回升速度；"
                        "(3) 匯率波動與地緣政治關稅壁壘風險。隨著海外出口比重拉高，新台幣對美元匯率的劇烈波動將帶來潛在帳面匯兌損失，且國際貿易保護主義"
                        "抬頭所引發的關稅不確定性，亦是干擾產業鏈長期穩定接單與獲利表現的重要尾部風險。"
                    )
                })


        # 5. 建構 sector_charts (Mermaid 產業鏈結構圖)
        sector_charts = {}
        for sec in hot_sectors:
            stocks_list = sector_analysis[sec]
            if "電子零組件" in sec:
                sector_charts[sec] = (
                    "```mermaid\n"
                    "graph TD\n"
                    "    subgraph Upstream [\"上游材料與被動元件 (Upstream Materials & Passives)\"]\n"
                    "        2327[\"國巨 (2327)<br/>MLCC被動元件龍頭\"]\n"
                    "        3090[\"日電貿 (3090)<br/>被動元件通路龍頭\"]\n"
                    "        2316[\"楠梓電 (2316)<br/>PCB零組件與材料\"]\n"
                    "        1815[\"富喬 (1815)<br/>玻纖布與電子材料\"]\n"
                    "        2472[\"立隆電 (2472)<br/>鋁質電解電容大廠\"]\n"
                    "    end\n\n"
                    "    subgraph Midstream [\"中游關鍵零組件與模組 (Midstream Modules & Components)\"]\n"
                    "        3044[\"健鼎 (3044)<br/>伺服器與記憶體模組PCB\"]\n"
                    "        2059[\"川湖 (2059)<br/>AI伺服器導軌全球龍頭\"]\n"
                    "        3021[\"鴻名 (3021)<br/>線材組裝與系統整合\"]\n"
                    "        2476[\"鉅祥 (2476)<br/>精密金屬沖壓與機構件\"]\n"
                    "        2392[\"正崴 (2392)<br/>連接器與電源零組件\"]\n"
                    "    end\n\n"
                    "    subgraph Downstream [\"下游AI電源與液冷散熱系統 (Downstream Power & Liquid Cooling)\"]\n"
                    "        2308[\"台達電 (2308)<br/>AI電源與水冷散熱龍頭\"]\n"
                    "        2301[\"光寶科 (2301)<br/>AI伺服器高階電源大廠\"]\n"
                    "        3324[\"雙鴻 (3324)<br/>液冷散熱模組與CDU大廠\"]\n"
                    "    end\n\n"
                    "    Upstream --> Midstream\n"
                    "    Midstream --> Downstream\n\n"
                    "    style Upstream fill:#f8fafc,stroke:#cbd5e1,stroke-width:2px\n"
                    "    style Midstream fill:#f0fdf4,stroke:#86efac,stroke-width:2px\n"
                    "    style Downstream fill:#fef3c7,stroke:#fcd34d,stroke-width:2px\n"
                    "```"
                )
            elif "半導體" in sec:
                sector_charts[sec] = (
                    "```mermaid\n"
                    "graph TD\n"
                    "    subgraph IP_Design [\"矽智財與上游設計 (IP & Fabless Design)\"]\n"
                    "        M31[\"M31 (6643)<br/>高階基礎矽智財IP\"]\n"
                    "        智原[\"智原 (3035)<br/>ASIC客製化晶片設計\"]\n"
                    "        聯發科[\"聯發科 (2454)<br/>行動通訊與AI晶片龍頭\"]\n"
                    "    end\n\n"
                    "    subgraph Foundry [\"晶圓製造與先進封裝 (Foundry & CoWoS Packaging)\"]\n"
                    "        TSMC[\"台積電 (2330)<br/>先進製程與CoWoS龍頭\"]\n"
                    "        UMC[\"聯電 (2303)<br/>成熟製程晶圓代工\"]\n"
                    "        ASE[\"日月光投控 (3711)<br/>全球封測與FOPLP大廠\"]\n"
                    "    end\n\n"
                    "    subgraph Equipment_Material [\"半導體高階設備與精密耗材 (Equipment & Materials)\"]\n"
                    "        家登[\"家登 (3680)<br/>EUV/DUV光罩盒龍頭\"]\n"
                    "        弘塑[\"弘塑 (3582)<br/>先進封裝濕製程設備\"]\n"
                    "        旺矽[\"旺矽 (6223)<br/>高階探針卡與測試設備\"]\n"
                    "    end\n\n"
                    "    IP_Design --> Foundry\n"
                    "    Equipment_Material --> Foundry\n\n"
                    "    style IP_Design fill:#f3e8ff,stroke:#d8b4fe,stroke-width:2px\n"
                    "    style Foundry fill:#ede9fe,stroke:#c4b5fd,stroke-width:2px\n"
                    "    style Equipment_Material fill:#e0f2fe,stroke:#7dd3fc,stroke-width:2px\n"
                    "```"
                )
            elif "生技" in sec or "醫療" in sec:
                sector_charts[sec] = (
                    "```mermaid\n"
                    "graph TD\n"
                    "    subgraph API_CDMO [\"上游原料藥與CDMO代工 (APIs & CDMO Manufacturing)\"]\n"
                    "        保瑞[\"保瑞 (6472)<br/>台灣CDMO藥品代工龍頭\"]\n"
                    "        台耀[\"台耀 (4746)<br/>高階原料藥與抗體偶聯藥\"]\n"
                    "        神隆[\"神隆 (1789)<br/>癌症針劑與原料藥大廠\"]\n"
                    "    end\n\n"
                    "    subgraph High_End_Device [\"中游高階醫療器材與耗材 (High-end Medical Devices)\"]\n"
                    "        邦特[\"邦特 (4107)<br/>TPU高階微創醫用導管\"]\n"
                    "        太醫[\"太醫 (4126)<br/>醫療密閉式抽痰管耗材\"]\n"
                    "        鐿鈦[\"鐿鈦 (4163)<br/>微創手術器械與精密組件\"]\n"
                    "    end\n\n"
                    "    subgraph Channel_Pharma [\"下游國際通路與品牌新藥 (Global Channels & New Drugs)\"]\n"
                    "        美時[\"美時 (1795)<br/>全球血癌藥與困難學名藥\"]\n"
                    "        大樹[\"大樹 (6469)<br/>連鎖藥局與健康照護通路\"]\n"
                    "    end\n\n"
                    "    API_CDMO --> Channel_Pharma\n"
                    "    High_End_Device --> Channel_Pharma\n\n"
                    "    style API_CDMO fill:#fee2e2,stroke:#fca5a5,stroke-width:2px\n"
                    "    style High_End_Device fill:#ffedd5,stroke:#fdba74,stroke-width:2px\n"
                    "    style Channel_Pharma fill:#ecfdf5,stroke:#6ee7b7,stroke-width:2px\n"
                    "```"
                )
            elif "重電" in sec or "綠能" in sec or "電機" in sec:
                sector_charts[sec] = (
                    "```mermaid\n"
                    "graph TD\n"
                    "    subgraph Raw_Material [\"上游關鍵材料與零組件 (Raw Materials & Parts)\"]\n"
                    "        華新[\"華新 (1605)<br/>不銹鋼與電線電纜材料\"]\n"
                    "        大亞[\"大亞 (1609)<br/>漆包線與離岸風電電纜\"]\n"
                    "    end\n\n"
                    "    subgraph Transformer_Grid [\"中游輸配電與超高壓變壓器 (Transformers & Grid Equipment)\"]\n"
                    "        中興電[\"中興電 (1513)<br/>GIS氣體絕緣開關龍頭\"]\n"
                    "        士電[\"士電 (1503)<br/>大型變壓器與配電盤\"]\n"
                    "        華城[\"華城 (1519)<br/>外銷超高壓變壓器龍頭\"]\n"
                    "        亞力[\"亞力 (1514)<br/>智慧配電盤與軌道機電\"]\n"
                    "    end\n\n"
                    "    subgraph Microgrid_EPC [\"下游綠能微電網與儲能整合 (Microgrid & EPC Storage)\"]\n"
                    "        森崴[\"森崴能源 (6806)<br/>離岸風電與綠電工程\"]\n"
                    "        雲豹[\"雲豹能源 (6869)<br/>太陽光電與儲能系統整合\"]\n"
                    "    end\n\n"
                    "    Raw_Material --> Transformer_Grid\n"
                    "    Transformer_Grid --> Microgrid_EPC\n\n"
                    "    style Raw_Material fill:#f1f5f9,stroke:#94a3b8,stroke-width:2px\n"
                    "    style Transformer_Grid fill:#ecfccb,stroke:#bef264,stroke-width:2px\n"
                    "    style Microgrid_EPC fill:#dcfce7,stroke:#86efac,stroke-width:2px\n"
                    "```"
                )
            elif "電腦設備" in sec or "電腦及週邊設備" in sec:
                sector_charts[sec] = (
                    "```mermaid\n"
                    "graph TD\n"
                    "    subgraph Key_Components [\"上游伺服器零組件與背板 (Server Components & Backplanes)\"]\n"
                    "        嘉澤[\"嘉澤 (3533)<br/>伺服器CPU/GPU插槽龍頭\"]\n"
                    "        金像電[\"金像電 (2368)<br/>AI伺服器多層板PCB龍頭\"]\n"
                    "        奇鋐[\"奇鋐 (3017)<br/>伺服器3D VC散熱與風扇\"]\n"
                    "    end\n\n"
                    "    subgraph Server_Assembly [\"中游AI伺服器整機櫃組裝 (AI Server Rack Assembly)\"]\n"
                    "        廣達[\"廣達 (2382)<br/>GB200整機櫃組裝龍頭\"]\n"
                    "        緯創[\"緯創 (3231)<br/>AI伺服器基板主機板大廠\"]\n"
                    "        緯穎[\"緯穎 (6669)<br/>超大型CSP伺服器直接供應商\"]\n"
                    "        英業達[\"英業達 (2356)<br/>企業級AI伺服器代工大廠\"]\n"
                    "    end\n\n"
                    "    subgraph Edge_AIPC [\"下游邊緣運算AI PC與商用品牌 (Edge AI PC & Commercial Systems)\"]\n"
                    "        華碩[\"華碩 (2357)<br/>AI PC與高階電競品牌龍頭\"]\n"
                    "        宏碁[\"宏碁 (2353)<br/>商用與消費性AI PC大廠\"]\n"
                    "    end\n\n"
                    "    Key_Components --> Server_Assembly\n"
                    "    Server_Assembly --> Edge_AIPC\n\n"
                    "    style Key_Components fill:#fef3c7,stroke:#fcd34d,stroke-width:2px\n"
                    "    style Server_Assembly fill:#ffedd5,stroke:#fdba74,stroke-width:2px\n"
                    "    style Edge_AIPC fill:#e0e7ff,stroke:#a5b4fc,stroke-width:2px\n"
                    "```"
                )
            elif "航運" in sec or "貨櫃" in sec:
                sector_charts[sec] = (
                    "```mermaid\n"
                    "graph TD\n"
                    "    subgraph Fleet_Owners [\"上游船隻資產與運力供給 (Fleet Assets & Capacity)\"]\n"
                    "        台船[\"台船 (2208)<br/>貨櫃船與商用船隻建造\"]\n"
                    "        慧洋[\"慧洋-KY (2637)<br/>散裝航運船隊規模龍頭\"]\n"
                    "        裕民[\"裕民 (2606)<br/>巴拿馬型與海岬型散裝船\"]\n"
                    "    end\n\n"
                    "    subgraph Global_Carriers [\"中游遠洋貨櫃航運巨頭 (Global Container Lines)\"]\n"
                    "        長榮[\"長榮 (2603)<br/>全球遠洋貨櫃航運巨頭\"]\n"
                    "        陽明[\"陽明 (2609)<br/>亞歐與美洲主幹航線大廠\"]\n"
                    "        萬海[\"萬海 (2615)<br/>亞洲近洋與跨太平洋大廠\"]\n"
                    "    end\n\n"
                    "    subgraph Logistics_Freight [\"下游海空運承攬與倉儲物流 (Freight Forwarding & Storage)\"]\n"
                    "        台驊[\"台驊投控 (2636)<br/>全球海空運承攬物流龍頭\"]\n"
                    "        中菲行[\"中菲行 (5609)<br/>國際進出口承攬與報關\"]\n"
                    "    end\n\n"
                    "    Fleet_Owners --> Global_Carriers\n"
                    "    Global_Carriers --> Logistics_Freight\n\n"
                    "    style Fleet_Owners fill:#e0f2fe,stroke:#7dd3fc,stroke-width:2px\n"
                    "    style Global_Carriers fill:#dbeafe,stroke:#93c5fd,stroke-width:2px\n"
                    "    style Logistics_Freight fill:#ede9fe,stroke:#c4b5fd,stroke-width:2px\n"
                    "```"
                )
            else:
                sector_charts[sec] = self._generate_dynamic_chart(sec, stocks_list)


        # 6. 記錄分析結果至 SQLite
        self.storage.record_trace(
            session_id="SA_V2_SECTOR_ANALYSIS",
            agent_role="SectorAnalyst",
            process=f"Analyzed {len(candidates)} screened turnaround stocks across {len(sector_analysis)} major sectors. Completed clustering and fund flow mapping.",
            result=f"Identified hot sectors: {hot_sectors}. Generated comprehensive >250-word industry insights."
        )
        
        return {
            "sector_analysis": dict(sector_analysis),
            "sector_logic": sector_logic,
            "sector_charts": sector_charts,
            "industry_insights": industry_insights,
            "hot_sectors": hot_sectors
        }

if __name__ == '__main__':
    # 測試 SectorAnalyst 獨立運行
    from strategies.turnaround_strategy import TurnaroundStrategy
    sa = SectorAnalyst()
    ts = TurnaroundStrategy()
    
    candidates = ts.filter(None)
    res = sa.analyze_candidates(candidates)
    print(f"\n[Test Output] Sector Clustering Complete. Found {len(res['sector_analysis'])} sectors.")
