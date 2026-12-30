#!/usr/bin/env python3
"""Build the Chinese pages in zh/ from the English pages.

Run from the repository root after editing an English page:

    python3 tools/build_zh.py

Each English page is copied, its asset paths are pointed one level up, the
Google Fonts and cdnjs links are swapped for self-hosted copies (so the pages
do not depend on services that can be slow or blocked in mainland China), and
the text is replaced using the tables below. A replacement that no longer
matches the English source stops the build, which is the cue to update the
Chinese text here.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://zhurt0.github.io/rentianzhu/"
PAGES = ["index.html", "about.html", "teaching.html", "links.html"]

META = {
    "index.html": ("朱任天 Rentian Zhu | 哥本哈根商学院经济学博士研究生",
                   "朱任天（Rentian Zhu），哥本哈根商学院经济学博士研究生，哥本哈根大学 Pioneer Centre for AI 附属研究员。研究领域为人工智能、劳动经济学与福祉，使用丹麦登记数据和大语言模型。"),
    "about.html": ("关于我 | 朱任天",
                   "朱任天的个人简历、教育背景、家乡，以及在牛津大学、法兰西公学院和芝加哥大学的学术访问经历。"),
    "teaching.html": ("教学 | 朱任天",
                      "朱任天在哥本哈根商学院和香港中文大学（深圳）担任助教的课程，包括计量经济学与微观经济学。"),
    "links.html": ("实用链接 | 朱任天",
                   "朱任天整理的实用链接：Beautiful Danish Data（基于丹麦登记数据的经济学论文指南）与常用 Stata 命令。"),
}

PAPER = "<em>The Role of Employment and Employers in Mental Health</em>"

# (English fragment, Chinese fragment). Applied to every page that contains it.
COMMON = [
    ('<p class="motto">Genius is 1% inspiration and 99% tokens.</p>', '<p class="motto">天才就是 1% 的灵感加 99% 的 token。</p>'),
    ('<span class="draft-note">(draft coming soon)</span>', '<span class="draft-note">（初稿即将发布）</span>'),
    ("<span>Department of Economics</span>", "<span>经济学系</span>"),
    ("<h1>Rentian Zhu</h1>", "<h1>朱任天</h1>"),
    ("<p>PhD Fellow in Economics (2024&ndash;2028)</p>", "<p>经济学博士研究生（2024&ndash;2028）</p>"),
    ("<p>Copenhagen Business School</p>", "<p>哥本哈根商学院</p>"),
    ('<p class="header-affiliation">Affiliated Researcher, <a href="https://www.aicentre.dk/" target="_blank">Pioneer Centre for AI</a>, University of Copenhagen</p>',
     '<p class="header-affiliation">哥本哈根大学 <a href="https://www.aicentre.dk/" target="_blank">Pioneer Centre for AI</a> 附属研究员</p>'),
    (">Home</a>", ">首页</a>"),
    (">Research</a>", ">研究</a>"),
    (">Teaching</a>", ">教学</a>"),
    (">Links</a>", ">链接</a>"),
    (">About Me</a>", ">关于我</a>"),
    ("<p>&copy; 2026 Rentian Zhu. All rights reserved.</p>", "<p>&copy; 2026 朱任天 版权所有</p>"),
]

PER_PAGE = {
    "index.html": [
        ('alt="Rentian Zhu" class="profile-img"', 'alt="朱任天" class="profile-img"'),
        ('<h2 class="profile-name">Rentian Zhu <span class="nowrap">(<span lang="zh" class="zh-name">朱任天</span>)</span></h2>',
         '<h2 class="profile-name">朱任天 <span class="nowrap profile-latin">Rentian Zhu</span></h2>'),
        ('<p class="profile-title">PhD Fellow in Economics <span class="nowrap">(2024&ndash;2028)</span></p>',
         '<p class="profile-title">经济学博士研究生<span class="nowrap">（2024&ndash;2028）</span></p>'),
        ('<p class="profile-institution">Copenhagen Business School</p>', '<p class="profile-institution">哥本哈根商学院</p>'),
        ('Affiliated Researcher, <a href="https://www.aicentre.dk/" target="_blank">Pioneer Centre for AI</a><br>University of Copenhagen</p>',
         '哥本哈根大学 <a href="https://www.aicentre.dk/" target="_blank">Pioneer Centre for AI</a><br>附属研究员</p>'),
        ('<i class="fas fa-download"></i> CV', '<i class="fas fa-download"></i> 简历'),
        ('target="_blank">CBS profile</a> <a href="https://research.cbs.dk/en/persons/rentian-zhu/" target="_blank">CBS Research Portal</a> <a href="https://www.aicentre.dk/people/rentian-zhu" target="_blank">Pioneer Centre</a>',
         'target="_blank">哥本哈根商学院主页</a> <a href="https://research.cbs.dk/en/persons/rentian-zhu/" target="_blank">CBS 研究门户</a> <a href="https://www.aicentre.dk/people/rentian-zhu" target="_blank">Pioneer Centre</a>'),
        ('<h2 class="biography-title">Biography</h2>', '<h2 class="biography-title">个人简介</h2>'),
        ('Hello! I am a PhD Fellow (2024&ndash;2028) in Economics at <a href="https://www.cbs.dk/en/research/departments-and-centres/department-of-economics" target="_blank">Copenhagen Business School</a>. After the PhD I will be a Postdoctoral Researcher at the <a href="https://www.economics.ku.dk/" target="_blank">Department of Economics, University of Copenhagen</a> (expected).',
         '你好！我是<a href="https://www.cbs.dk/en/research/departments-and-centres/department-of-economics" target="_blank">哥本哈根商学院</a>经济学博士研究生（2024&ndash;2028）。博士毕业后，我将在<a href="https://www.economics.ku.dk/" target="_blank">哥本哈根大学经济学系</a>从事博士后研究（预计）。'),
        ('My research sits at the intersection of <strong>AI</strong>, <strong>labor</strong>, and <strong>wellbeing</strong>. I ask how people live and how they can live better: how work shapes wellbeing, and how technological change&mdash;from patents to large language models&mdash;reshapes the opportunities workers have. I answer these questions by combining Danish register microdata with survey, experimental and unstructured data, such as job postings and patent applications, and by using large language models as measurement tools.',
         '我的研究处于<strong>人工智能</strong>、<strong>劳动经济学</strong>与<strong>福祉</strong>的交叉领域。我关心人们如何生活，以及如何生活得更好：工作如何影响人的幸福感，技术变革（从专利到大语言模型）又如何重塑劳动者的机会。为回答这些问题，我将丹麦登记微观数据与调查数据、实验数据，以及招聘广告、专利申请等非结构化数据结合起来，并把大语言模型用作测量工具。'),
        ('<p class="biography-text">Email: ', '<p class="biography-text">邮箱：'),
        ('<h3 class="updates-title">Updates</h3>', '<h3 class="updates-title">近况</h3>'),
        ('<span class="updates-stamp">Last updated December 7</span>', '<span class="updates-stamp">最近更新：12月7日</span>'),
        ('<span class="update-date">Dec 2026</span>', '<span class="update-date">2026年12月</span>'),
        ('<span class="update-date">Oct 2026</span>', '<span class="update-date">2026年10月</span>'),
        ('<span class="update-date">Aug 2026</span>', '<span class="update-date">2026年8月</span>'),
        ('<span class="update-date">May 2026</span>', '<span class="update-date">2026年5月</span>'),
        ('<span class="update-date">Apr 2026</span>', '<span class="update-date">2026年4月</span>'),
        ('After my PhD, I will join the <a href="https://www.economics.ku.dk/" target="_blank">Department of Economics at the University of Copenhagen</a> as a Postdoctoral Researcher for one year (expected 2028&ndash;2029).',
         '博士毕业后，我将加入<a href="https://www.economics.ku.dk/" target="_blank">哥本哈根大学经济学系</a>，担任为期一年的博士后研究员（预计 2028&ndash;2029 年）。'),
        ('I have joined the <a href="https://www.aicentre.dk/" target="_blank">Pioneer Centre for AI</a> at the University of Copenhagen as an Affiliated Researcher.',
         '我已加入哥本哈根大学 <a href="https://www.aicentre.dk/" target="_blank">Pioneer Centre for AI</a>，担任附属研究员。'),
        (f'I presented our paper {PAPER} at the CBS WELLAB workshop.',
         f'我在 CBS WELLAB 研讨会上报告了论文 {PAPER}。'),
        (f'I presented our paper {PAPER} at EEA 2026 in Dublin.',
         f'我在都柏林举行的 EEA 2026 年会上报告了论文 {PAPER}。'),
        ('I attended the <a href="https://econincubator.uchicago.edu/events/ai-in-the-workplace-conference/" target="_blank">AI in the Workplace Conference</a> at UChicago, May 27&ndash;30.',
         '5月27&ndash;30日，我参加了芝加哥大学的 <a href="https://econincubator.uchicago.edu/events/ai-in-the-workplace-conference/" target="_blank">AI in the Workplace Conference</a>。'),
        (f'I presented our paper {PAPER} at SOLE 2026 in Denver, May 1&ndash;2.',
         f'5月1&ndash;2日，我在丹佛举行的 SOLE 2026 年会上报告了论文 {PAPER}。'),
        ('I visited the <a href="https://www.college-de-france.fr/en" target="_blank">Coll&egrave;ge de France</a> from April 6, hosted by <a href="https://www.college-de-france.fr/en/person/philippe-aghion" target="_blank">Philippe Aghion</a> and Antonin Bergeaud.',
         '自4月6日起，我访问了<a href="https://www.college-de-france.fr/en" target="_blank">法兰西公学院（Coll&egrave;ge de France）</a>，由 <a href="https://www.college-de-france.fr/en/person/philippe-aghion" target="_blank">Philippe Aghion</a> 和 Antonin Bergeaud 接待。'),
        ('Show all updates <i class="fas fa-chevron-down"></i>', '显示全部近况 <i class="fas fa-chevron-down"></i>'),
        ('Show fewer updates <i class="fas fa-chevron-up"></i>', '收起 <i class="fas fa-chevron-up"></i>'),
        ('<h2 class="section-title">Research</h2>', '<h2 class="section-title">研究</h2>'),
        ('<h3>Work in Progress</h3>', '<h3>进行中的研究</h3>'),
        ('<h3>Working Papers</h3>', '<h3>工作论文</h3>'),
        ('<h3>Research Stay and Visits</h3>', '<h3>学术访问</h3>'),
        ('<p>Presented at DGPE 2025. Presented by coauthors at a CEPR and Bank of Italy conference, CEU, ECB and CBS.</p>',
         '<p>本人报告于 DGPE 2025；合作者报告于 CEPR 与意大利银行（Bank of Italy）会议、中欧大学（CEU）、欧洲中央银行（ECB）和哥本哈根商学院（CBS）。</p>'),
        ('<p>Presented at EEA 2026, SOLE 2026, DGPE 2026, the Applied Micro Group Seminar at the University of Oxford and the CBS WELLAB workshop. Presented by coauthors at Princeton, NUS, CUHK, NHH and the Econometric Society.</p>',
         '<p>本人报告于 EEA 2026、SOLE 2026、DGPE 2026、牛津大学应用微观经济学研讨会（Applied Micro Group Seminar）以及 CBS WELLAB 研讨会；合作者报告于普林斯顿大学、新加坡国立大学（NUS）、香港中文大学（CUHK）、挪威经济学院（NHH）以及计量经济学会（Econometric Society）会议。</p>'),
        ('<i class="fas fa-align-left"></i> Abstract</summary>', '<i class="fas fa-align-left"></i> 摘要</summary>'),
        ("<p>How does population aging change the direction of innovation and who benefits from it? We use language models to link U.S. utility patents to detailed consumption categories and combine these links with household expenditure data over 1972&ndash;2019. As the baby boomer cohort aged, patenting shifted toward products consumed disproportionately by older households. Using demographic variation in market size, we show that increases in demand raise patenting in the corresponding product categories. We also find that innovation is followed by persistent declines in relative prices, benefiting consumers whose baskets receive more innovation. A calibrated model of directed innovation explains how these forces interact. As a large cohort ages, its changing consumption patterns expand markets for products consumed by older households, drawing R&amp;D toward them. The resulting quality improvements increase older households' purchasing power relative to that of the young.</p>",
         '<p>人口老龄化如何改变创新的方向，谁又从中受益？我们用语言模型把美国发明专利与细分的消费品类对应起来，并与 1972&ndash;2019 年的家庭支出数据相结合。随着婴儿潮一代步入老年，专利活动转向了老年家庭消费占比更高的产品。利用人口结构带来的市场规模变化，我们发现需求上升会提高相应产品类别的专利数量。我们还发现，创新之后相对价格会持续下降，消费篮子中获得更多创新的消费者因此受益。一个经过校准的定向创新模型解释了这些力量如何相互作用：当一个庞大的出生队列变老时，其消费结构的变化扩大了老年家庭所消费产品的市场，把研发吸引到这些产品上；由此带来的质量改进提高了老年家庭相对于年轻人的购买力。</p>'),
        ("<p>How does employment affect workers' mental health, and how do employers mediate this relationship? We investigate these questions on employer-employee matched data for Denmark from 2008 onwards, linked to administrative records on mental-health prescriptions. We leverage job starts and job separations in a dynamic difference-in-differences design, comparing workers with &ldquo;soon-to-be-treated&rdquo; peers, matched on pre-treatment mental-health histories and demographics. Results indicate that job losses produce an increase in the incidence of mental health medication of about 20&ndash;25%, while job finding generates a symmetric decline in medication of about 15&ndash;20%. The beneficial effects of employment are especially strong in firms with low prevalence of mental health issues, and muted in firms with high prevalence. Using the same empirical set-up for firm-to-firm transitions without intervening unemployment, we find that employee mental health experiences changes of the same sign as the differential in the firm-level mental health.</p>",
         '<p>就业如何影响劳动者的心理健康，雇主又在其中起什么作用？我们使用丹麦 2008 年以来的雇主—雇员匹配数据，并将其与心理健康类处方药的行政记录相链接，来研究这两个问题。我们利用入职和离职事件，采用动态双重差分设计，把劳动者与&ldquo;即将受到处理&rdquo;的同类劳动者相比较，并按处理前的心理健康史和人口特征进行匹配。结果表明，失去工作使心理健康用药的发生率上升约 20&ndash;25%，而找到工作则带来对称的下降，降幅约 15&ndash;20%。在心理健康问题发生率低的企业，就业的有益效应尤其明显；在发生率高的企业，这种效应则被削弱。把同样的实证设计用于中间没有失业的企业间工作转换，我们发现员工心理健康的变化方向与两家企业心理健康水平之差的方向一致。</p>'),
        ('<p>Under review at the <em>Journal of Economic Behavior &amp; Organization</em>.</p>', '<p>正在 <em>Journal of Economic Behavior &amp; Organization</em> 审稿中。</p>'),
        ('<i class="fas fa-file-alt"></i> Working paper</a>', '<i class="fas fa-file-alt"></i> 工作论文</a>'),
        ('<p>Media coverage: ', '<p>媒体报道：'),
        ('Mandag Morgen</a>, &ldquo;', 'Mandag Morgen</a>，&ldquo;'),
        ('&rdquo; (November 2026)</p>', '&rdquo;（2026年11月）</p>'),
        ('<p>Presented at the workshop <em>Applying LLMs and GenAI in Innovation Economics</em>, Aalborg University Business School, December 2025.</p>',
         '<p>报告于奥尔堡大学商学院研讨会 <em>Applying LLMs and GenAI in Innovation Economics</em>（2025年12月）。</p>'),
        ('<i class="fas fa-file-pdf"></i> Online appendix</a>', '<i class="fas fa-file-pdf"></i> 在线附录</a>'),
        ('<i class="fas fa-play-circle"></i> Video explainer (4 min)</summary>', '<i class="fas fa-play-circle"></i> 视频讲解（4 分钟，英文）</summary>'),
        ('Your browser cannot play this video. ', '您的浏览器无法播放此视频。'),
        ('>Download the explainer (MP4)</a>.', '>下载视频（MP4）</a>。'),
        ('<h4>University of Chicago, May 2026</h4>', '<h4>芝加哥大学，2026年5月</h4>'),
        ('<h4>Coll&egrave;ge de France and Banque de France, April 2026</h4>', '<h4>法兰西公学院与法兰西银行，2026年4月</h4>'),
        ('<h4>University of Oxford, March 2026</h4>', '<h4>牛津大学，2026年3月</h4>'),
        ('<h4>University of Oxford, Trinity Term 2025</h4>', '<h4>牛津大学，2025年三一学期</h4>'),
    ],
    "about.html": [
        ('<h2 class="section-title">About Me</h2>', '<h2 class="section-title">关于我</h2>'),
        ('<i class="fas fa-download"></i> Curriculum Vitae (PDF)</a>', '<i class="fas fa-download"></i> 个人简历（PDF，英文）</a>'),
        ('<span class="sc">Figure 1.</span> Revealed location choices of the author', '<span class="sc">图 1.</span> 作者的“显示性”居住地选择'),
        ('<span class="sc">Table 1.</span> Summary statistics (N = 1)', '<span class="sc">表 1.</span> 描述性统计（N = 1）'),
        ('<th>Variable</th><th>Value</th>', '<th>变量</th><th>取值</th>'),
        ('<td>PhD Fellow, CBS (2024&ndash;2028)</td>', '<td>哥本哈根商学院博士研究生（2024&ndash;2028）</td>'),
        ('<td>Advanced Economics and Finance, CBS, 2024</td>', '<td>高级经济学与金融学，哥本哈根商学院，2024</td>'),
        ('<td>Business Administration, CUHK-Shenzhen, 2022</td>', '<td>工商管理，香港中文大学（深圳），2022</td>'),
        ('<td>Quzhou, Zhejiang</td>', '<td>浙江衢州</td>'),
        ('<td>Mandarin, English</td>', '<td>普通话、英语</td>'),
        ('<p class="fig-notes">Source: author\'s <a href="images/CV_Rentian_Zhu_2025_01.pdf" target="_blank">CV</a>. Standard errors not reported.</p>',
         '<p class="fig-notes">数据来源：作者<a href="images/CV_Rentian_Zhu_2025_01.pdf" target="_blank">简历</a>。未报告标准误。</p>'),
        ('>Quzhou</text>', '>衢州</text>'),
        ('>Shenzhen</text>', '>深圳</text>'),
        ('>Copenhagen</text>', '>哥本哈根</text>'),
        ('>Vancouver</text>', '>温哥华</text>'),
        ('>Oxford</text>', '>牛津</text>'),
        ('>Oxford, Paris</text>', '>牛津、巴黎</text>'),
        ('>Chicago</text>', '>芝加哥</text>'),
        ('>longitude</text>', '>经度</text>'),
        ('>year →</text>', '>年份 →</text>'),
        ('<h2 class="section-title">On my name</h2>', '<h2 class="section-title">名字的由来</h2>'),
        ('<h2 class="section-title">Four stories</h2>',
         '<h2 class="section-title">四个故事</h2>'),
        ('<p class="stories-lead">There is something of me in these four stories.</p>',
         '<p class="stories-lead">这四个故事里有我的影子。</p>'),
        ('<span class="story-title">Line Three</span>\n                    <span class="story-alt" lang="zh">三号线</span>',
         '<span class="story-title">三号线</span>\n                    <span class="story-alt" lang="en">Line Three</span>'),
        ('<span class="story-line">“Two lines will do it.”</span>',
         '<span class="story-line">“两条线就够了。”</span>'),
        ('<span class="story-title">The Control Group</span>\n                    <span class="story-alt" lang="zh">对照组</span>',
         '<span class="story-title">对照组</span>\n                    <span class="story-alt" lang="en">The Control Group</span>'),
        ('<span class="story-line">“So I’m your control group.”</span>',
         '<span class="story-line">“那我就是<wbr>你的对照组。”</span>'),
        ('<span class="story-title">The Interpreter</span>\n                    <span class="story-alt" lang="zh">翻译</span>',
         '<span class="story-title">翻译</span>\n                    <span class="story-alt" lang="en">The Interpreter</span>'),
        ('<span class="story-line">“When he was small and told a lie, he touched his nose.”</span>',
         '<span class="story-line">“他小时候说谎，会摸鼻子。”</span>'),
        ('<span class="story-title">Please Knock</span>\n                    <span class="story-alt" lang="zh">请敲门</span>',
         '<span class="story-title">请敲门</span>\n                    <span class="story-alt" lang="en">Please Knock</span>'),
        ('<span class="story-line">“These. Throw them out?”</span>',
         '<span class="story-line">“这个，扔不扔？”</span>'),
        ('<p class="stories-note">The characters and events are fictional. PDFs, Chinese first, then English.</p>',
         '<p class="stories-note">人物和情节是虚构的。PDF，先中文，后英文。</p>'),
    ],
    "teaching.html": [
        ('<h2 class="section-title">Teaching</h2>', '<h2 class="section-title">教学</h2>'),
        ('<h3>Copenhagen Business School</h3>', '<h3>哥本哈根商学院</h3>'),
        ('<h3>The Chinese University of Hong Kong, Shenzhen</h3>', '<h3>香港中文大学（深圳）</h3>'),
        ('<h4>Econometrics (&Oslash;konometri)</h4>', '<h4>计量经济学（&Oslash;konometri）</h4>'),
        ('<h4>Microeconomics</h4>', '<h4>微观经济学</h4>'),
        ('<p>Term: Fall &middot; Offered: 2024</p>', '<p>学期：秋季 &middot; 年份：2024</p>'),
        ('<p>Term: Summer &middot; Offered: 2021</p>', '<p>学期：夏季 &middot; 年份：2021</p>'),
        ('<p>Term: Fall &middot; Offered: 2019</p>', '<p>学期：秋季 &middot; 年份：2019</p>'),
        ('<p>Teaching Assistant &middot; Lectures and tutorials in English</p>', '<p>助教 &middot; 英文授课与辅导课</p>'),
        ('<p>Undergraduate Teaching Assistant</p>', '<p>本科生助教</p>'),
        ('<p>Teaching Assistant</p>', '<p>助教</p>'),
    ],
    "links.html": [
        ('<h2 class="section-title">Useful Links</h2>', '<h2 class="section-title">实用链接</h2>'),
        ('<h3>Data</h3>', '<h3>数据</h3>'),
        ('<p>Write locally. Test synthetically. Run at DST. 100,000 made-up people in files shaped like Statistics Denmark&rsquo;s research registers, with the real dataset names, variable names and codes, for writing and testing the first version of your code.</p>',
         '<p>本地编写，合成数据上测试，到 DST 运行。10 万个虚构的人，写成和丹麦统计局研究登记库同样形状的文件，数据集名称、变量名和代码都是真实的，用来写出并测试第一版代码。</p>'),
        ('<p>A field guide to economics published with Danish administrative data: summaries of Top 5, AEJ, <em>Review of Economics and Statistics</em>, <em>Economic Journal</em>, <em>Journal of Labor Economics</em> and <em>Journal of Public Economics</em> papers built on Danish registers, the same papers grouped by theme, and a variable map of the registers at the individual and firm level.</p>',
         '<p>一份面向经济学研究者的丹麦行政登记数据指南：汇总了发表在五大顶刊、AEJ、<em>Review of Economics and Statistics</em>、<em>Economic Journal</em>、<em>Journal of Labor Economics</em> 和 <em>Journal of Public Economics</em> 上、基于丹麦登记数据的论文，并按主题分类，另附个人层面与企业层面登记数据的变量地图（网站为英文）。</p>'),
        ('<h3>Econometrics</h3>', '<h3>计量经济学</h3>'),
        ('<a href="did/">Difference-in-Differences: The Story of the Economists&rsquo; Workhorse</a>', '<a href="did/">双重差分法（Difference-in-Differences）：经济学家的主力方法</a>'),
        ('<p>A collection on difference-in-differences: what it is, where it came from, its modern versions for staggered, continuous and fuzzy designs, the Stata command for each, and the papers behind them. Includes 13 animated guides (also as MP4 videos, in English and Chinese) and a do-file that simulates a staggered panel and runs the main estimators.</p>',
         '<p>双重差分法资料合集：基本原理、发展历程、适用于交错处理、连续处理和模糊设计的各种新版本、对应的 Stata 命令以及相关文献。包含 13 个中英文动画讲解（也提供 MP4 视频），以及一个模拟交错处理面板并运行主要估计量的 do 文件。</p>'),
        ('<h3>Self Learning</h3>', '<h3>自学</h3>'),
        ('<h3>Demos</h3>', '<h3>演示</h3>'),
        ('<h4>Novel: You Can See Everything</h4>', '<h4>小说：You Can See Everything</h4>'),
        ('<p>A short story about Danish register data. In 2005 an employee at the statistics office deletes the population registers by mistake, and the office quietly replaces them with a simulated country, &ldquo;Little Denmark&rdquo;. Twenty years later a PhD student&rsquo;s AI assistant notices that the Danes never surprise it. A work of fiction: all characters and events are invented.</p>',
         '<p>一篇关于丹麦登记数据的短篇小说。2005 年，统计局的一名员工误删了人口登记数据，统计局悄悄用一个模拟出来的国家“小丹麦”顶替了它。二十年后，一位博士生的 AI 助手发现，丹麦人从不让它吃惊。本文纯属虚构，人物和情节均为编造。</p>'),
        ('<a href="https://zhurt0.github.io/figure-out/" target="_blank">Figure Out</a>', '<a href="https://zhurt0.github.io/figure-out/zh/" target="_blank">Figure Out</a>'),
        ('<a href="https://zhurt0.github.io/beautiful-danish-data/sandbox/" target="_blank">Danish Register Sandbox</a>', '<a href="https://zhurt0.github.io/beautiful-danish-data/zh/sandbox/" target="_blank">Danish Register Sandbox</a>'),
        ('<a href="https://zhurt0.github.io/beautiful-danish-data/" target="_blank">Beautiful Danish Data</a>', '<a href="https://zhurt0.github.io/beautiful-danish-data/zh/" target="_blank">Beautiful Danish Data</a>'),
        ("How the best charts in economics are made. All 60 of the American Economic Association&rsquo;s most-viewed Featured Charts from 2021 to 2026, redrawn with made-up data, each with the Stata code behind it. Copy the code and swap in your data, or give the skill to your AI agent.", "经济学里最好的图是怎么画出来的。收齐了美国经济学会 2021 到 2026 年浏览量最高的 60 张 Featured Charts，用虚构数据重画，每张都附 Stata 代码。可以复制代码、换上你的数据，也可以把 skill 交给你的 AI 助手。"),
        ('<a href="survey-agent-demo.html">Survey Agent: How Much Time Does AI Save You?</a>', '<a href="../survey-agent-demo.html">Survey Agent：AI 为你节省了多少时间？</a>'),
        ('<p>A survey answered by your own AI chatbot. Copy the prompt into the assistant you use every day, paste its reply back, then answer a few of the same questions yourself and compare. Nothing is saved.</p>',
         '<p>一份由你自己的 AI 聊天助手代答的问卷：把提示词复制到你日常使用的 AI 助手里，把它的回答粘贴回来，再亲自回答其中几道题并进行对比。不保存任何数据（页面为英文）。</p>'),
        ('<a href="urban-econ/">Self Learning Sample: Urban Economics</a>', '<a href="urban-econ/">Self Learning Sample: Urban Economics（自学样本：城市经济学）</a>'),
        ('<p>A record of teaching myself urban economics by asking an AI, with Copenhagen as the running example: notes in the order the questions were asked (land value capture, firm location, clinic closures, online consultations) with the papers behind them, two interactive models, and three short stories built on the same ideas.</p>',
         '<p>一次通过向 AI 提问来自学城市经济学的记录，以哥本哈根为例：按提问顺序整理的笔记（土地增值、公司选址、诊所关闭、在线问诊）及相关文献，两个可交互模型，以及基于同样概念写成的三个短篇。</p>'),
        ('<h4>Search your do-files for a string</h4>', '<h4>在 do 文件中搜索字符串</h4>'),
        ('<h3>Talks and Slides</h3>', '<h3>报告与幻灯片</h3>'),
        ('<p>This presentation was delivered at the Economics and Innovation of AI Network Workshop, as part of the "Applying LLMs and GenAI in Innovation Economics" Methods Fair.</p>',
         '<p>本报告发表于 Economics and Innovation of AI Network Workshop，属于“Applying LLMs and GenAI in Innovation Economics”方法展示环节（Methods Fair）。</p>'),
        ('<p>This lightning pitch demonstrates three practical applications for Claude Code: (1) automated documentation and exploration of GitHub replication packages, (2) large-scale conference paper scraping and organization, and (3) transformer-based NLP implementations for patent analysis.</p>',
         '<p>这场闪电演讲展示了 Claude Code 的三个实际应用：（1）自动梳理 GitHub 复现包并生成文档；（2）大规模抓取和整理会议论文；（3）用基于 Transformer 的自然语言处理方法分析专利。</p>'),
        ('<p>This presentation was delivered at the Economics and Innovation of AI Workshop.</p>',
         '<p>本报告发表于 Economics and Innovation of AI Workshop。</p>'),
        ('<i class="fas fa-file-pdf"></i> Slides (PDF)</a>', '<i class="fas fa-file-pdf"></i> 幻灯片（PDF，英文）</a>'),
        ('<p>Lists every <code>.do</code> file in the working directory that contains the given string and shows the matching lines.</p>',
         '<p>列出当前工作目录下所有包含指定字符串的 <code>.do</code> 文件，并显示匹配的行。</p>'),
    ],
}

NAME_NOTE_ZH = '''<div class="name-note">
            <p>我的名字“任天”，取自“自任以天下之重”，意思是把天下的重担放在自己肩上。这句话出自《孟子》，说的是伊尹：他原本在有莘之野耕作，后来出来辅佐商汤、拯救百姓。</p>
            <blockquote>思天下之民匹夫匹妇有不被尧舜之泽者，若己推而内之沟中。其自任以天下之重如此。<cite>《孟子&middot;万章上》</cite></blockquote>
            <blockquote>他想到天下的百姓，哪怕只有一个普通男女没有享受到尧舜之道的恩泽，就像是自己把他们推进了沟里。他就是这样把天下的重任担在自己肩上。<cite>白话大意</cite></blockquote>
            <p>孟子在评论几位圣人时又提到了这一点：伯夷是“圣之清者”，柳下惠是“圣之和者”，而伊尹是“圣之任者”，也就是以天下为己任的圣人（《孟子&middot;万章下》）。《论语》里曾子的话说的也是同一个意思：“士不可以不弘毅，任重而道远。”（《论语&middot;泰伯》）</p>
            <p>这是一个需要慢慢长成的名字。我把它当作一种提醒：经济学归根结底，关心的是人们如何生活。</p>
        </div>'''


def must_replace(text, old, new, page):
    if old not in text:
        sys.exit(f"build_zh: text not found in {page} (update the translation table):\n  {old[:140]}")
    return text.replace(old, new)


def build(page):
    s = (ROOT / page).read_text(encoding="utf-8")
    url_en = BASE + ("" if page == "index.html" else page)
    url_zh = BASE + "zh/" + ("" if page == "index.html" else page)
    title, desc = META[page]

    # --- head ---
    s = must_replace(s, '<html lang="en">', '<html lang="zh-Hans">', page)
    s = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", s, count=1, flags=re.S)
    s = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + desc + m.group(2), s, count=1)
    s = re.sub(r'(<meta (?:property="og:description"|name="twitter:description") content=")[^"]*(")', lambda m: m.group(1) + desc + m.group(2), s)
    s = re.sub(r'(<meta (?:property="og:title"|name="twitter:title") content=")[^"]*(")', lambda m: m.group(1) + title + m.group(2), s)
    s = must_replace(s, '<meta property="og:site_name" content="Rentian Zhu">', '<meta property="og:site_name" content="朱任天">', page)
    s = must_replace(s, '<meta property="og:locale" content="en_US">', '<meta property="og:locale" content="zh_CN">', page)
    s = must_replace(s, f'<link rel="canonical" href="{url_en}">', f'<link rel="canonical" href="{url_zh}">', page)
    s = must_replace(s, f'<meta property="og:url" content="{url_en}">', f'<meta property="og:url" content="{url_zh}">', page)
    # self-hosted fonts and icons instead of Google Fonts / cdnjs
    s = re.sub(r'\s*<link rel="preconnect"[^>]*>', "", s)
    s, n = re.subn(r'<link rel="stylesheet" href="https://cdnjs\.cloudflare\.com/ajax/libs/font-awesome/[^"]*">',
                   '<link rel="stylesheet" href="vendor/fontawesome/css/all.min.css">', s)
    assert n == 1, page
    s, n = re.subn(r'<link href="https://fonts\.googleapis\.com/css2\?family=Lora[^"]*" rel="stylesheet">',
                   '<link rel="stylesheet" href="css/fonts-local.css">', s)
    assert n == 1, page
    s = re.sub(r'\s*<link href="https://fonts\.googleapis\.com/css2\?family=Noto\+Serif\+SC[^"]*" rel="stylesheet">', "", s)

    # --- language switch ---
    tail = "" if page == "index.html" else page
    en_switch = f'<div class="lang-switch"><span class="lang-current">EN</span><a href="zh/{tail}" lang="zh-Hans" hreflang="zh-Hans">中文</a></div>'
    zh_switch = f'<div class="lang-switch"><a href="../{tail}" lang="en" hreflang="en">EN</a><span class="lang-current">中文</span></div>'
    s = must_replace(s, en_switch, zh_switch, page)

    # --- body text ---
    for old, new in COMMON:
        if old in s:
            s = s.replace(old, new)
    for old, new in PER_PAGE[page]:
        s = must_replace(s, old, new, page)
    if page == "index.html":
        # coauthor lines: "With A, B and C"
        def coauthors(m):
            line = m.group(0).replace("<p>With ", "<p>合作者：").replace("</a>, <a", "</a>、<a").replace("</a> and <a", "</a>、<a")
            return line
        s = re.sub(r"<p>With <a.*?</p>", coauthors, s)
        # in the visits section the people are hosts and collaborators, not only coauthors
        head, sep, rest = s.partition("<h3>学术访问</h3>")
        assert sep, "visits heading missing"
        s = head + sep + rest.replace("<p>合作者：", "<p>访问交流：")
    if page == "about.html":
        s, n = re.subn(r'<div class="name-note">.*?</div>', lambda m: NAME_NOTE_ZH, s, count=1, flags=re.S)
        assert n == 1, "name note missing"
        s = s.replace("aria-label=\"Timeline of the author's locations by longitude, 2015 to 2028\"", 'aria-label="作者历年所在地的经度，2015 至 2028 年"')

    # --- asset paths: one level up ---
    s = re.sub(r'(?<=["\s])(css|js|images|files|vendor)/', r"../\1/", s)

    out = ROOT / "zh" / page
    out.parent.mkdir(exist_ok=True)
    out.write_text(s, encoding="utf-8")
    return out


if __name__ == "__main__":
    for p in PAGES:
        print("wrote", build(p).relative_to(ROOT))
    # the difference-in-differences collection has its own translation table
    import build_did_zh
    print("wrote", build_did_zh.build().relative_to(ROOT))
