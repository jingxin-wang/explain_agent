# explain_agent 先前思路 第一部分

> 该文件按照PPT从前到后回顾暑假及9月份期间推荐解释代理模型的思路

## 第一张PPT（预处理工作）

![ppt_1_preprocess](imgs/ppt_1_preprocess.png)

这张PPT很简单，主要展示了一大段文本（用户评论信息）经过处理精炼成一小段话的过程。其英文内容为：

>  I have a very old (20 plus years) Craftsman 1/4 sheet sander. I got it because you could cut down full sheets and clip them to the sander. Well after 20 years the clips are just plain worn out and no longer hold the sheets in place. Well 1/4 sheet adhesive backed paper is WAY too expensive, and I have not found any full sheet sticky back. I was just about to toss the sander in the garbage when I stumbled across these rolls. I decided to give them a shot and I'm so glad I did. **The adhesive sticks well to even my 20 year old rubber pad.** **The sandpaper is very durable and long lasting.** **I'm using this mainly for wood, but won't hesitate to go after metal or fiberglass (should the need arise).** **At only 20 cents a pop this is one of the most economical adhesive backed options around.** I'm gonna have to order a couple other grits cause this stuff is great." 

翻译成中文后，

> 我有一台使用了二十多年历史的 Craftsman 1/4 砂纸振动打磨机。当初买它是因为可以把整张砂纸裁成四份，然后用卡扣固定在打磨机上。但用了二十多年，卡扣已经完全磨损，夹不住砂纸了。而现在市面上 1/4 尺寸的背胶砂纸价格实在太贵，而且我也找不到整张的背胶砂纸。本来我都打算把这台打磨机扔掉，结果偶然发现了这种砂纸卷。我决定试试，结果非常惊喜。**粘胶在我这台用了 20 年的橡胶垫上依然粘得非常牢**。**砂纸本身也非常耐用、寿命长**。**我主要用它来打磨木材，但如果有需要，用来打磨金属或玻璃纤维我也完全不担心**。**而且每片只要 20 美分，是最经济实惠的背胶砂纸选择之一**。我打算再多买几个不同的砂纸目数，因为这东西实在太好用了。

而精炼后的评论英文内容为：

> The adhesive **sticks well** to my old sander pad, the sandpaper is **durable and economical**. I'll order other grits because it's great.

翻译成中文后，

> 粘胶在我这台旧打磨机的垫子上**黏得非常牢**，砂纸既**耐用**又**实惠**。我还会再买其他目数的，因为它真的很好用。

精炼方式：保留主观的阐述方式，但是文字更加简洁。（*还可以尝试使用客观分点的阐述方式*）

## 第二张PPT（多模态信息提取工作）

![ppt_2_multimodal_information](imgs/ppt_2_multimodal_information.png)

这张PPT展示了是否加入物品图片模态提取的物品特征总结差异。未加入图片提取的物品特征总结英文内容为（同一物品多个用户评论同时总结）：

> The Move-It 9299 dolly supports up to 200 lbs. It moves heavy items easily, reducing strain. Users find it strong and efficient on hard floors. However, it struggles on carpets and with uneven loads. Some report issues with wheel durability. Overall, it serves well for intended purposes.

翻译成中文后，

> Move-It 9299 搬运车最大承重可达 200 磅，能够轻松移动重物，减轻搬运负担。用户认为它在硬质地面上表现强劲、高效。然而，在地毯上使用或搬运不均匀的物品时表现较差。一些用户反映轮子的耐用性存在问题。总体来说，它在预期用途内表现良好。

而加入图片提取的物品特征总结英文内容为：

> The Move-It 9299 Tri-Dolly features **a 6-inch steel base with three caster wheels.** It supports up to 200 lbs, making furniture movement easy. The dolly is compact, **measuring 5 7/8 inches across, ideal for tight spaces.** Users find it strong and efficient on hard floors but less effective on carpets or uneven surfaces. Despite some limitations, it prevents back strain and works well for intended purposes.

翻译成中文后，

> Move-It 9299 三轮搬运小车**配备 6 英寸钢制底座和三个脚轮**，最大承重可达 200 磅，可轻松移动家具。小车结构紧凑，**直径约 5 又 7/8 英寸，非常适合狭小空间**。用户认为它在硬质地面上表现坚固高效，但在地毯或不平整的表面上效果较差。尽管有一些局限，它可以有效避免背部受力，在预期用途范围内表现良好。

可以看出，加入图片提取的物品特征总结更加丰富，它从物品图片中提取额外的信息，主要包括结构与尺寸细节、适用场景扩展等。

