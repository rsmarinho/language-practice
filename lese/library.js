// Histórias prontas: funcionam sem internet e sem chave.
// Alemão: frases [de, pt]; glossário "forma:lema:tradução" separado por "|" (formas de dicionário já vêm da lista de palavras).
// Japonês: tokens "superfície~leitura~forma de dicionário~tradução" separados por "|".
(function(){
const D=(id,title,theme,cefr,sen,gl)=>{const gloss={};gl.split('|').forEach(x=>{const[f,l,t]=x.split(':').map(s=>s.trim());if(f)gloss[f.toLowerCase()]={l:l||f,t:t||''}});
  return{id,title,theme,cefr,sentences:sen.map(([de,pt])=>({de,pt})),gloss}};
const J=(id,title,theme,cefr,sen)=>({id,title,theme,cefr,sentences:sen.map(([str,pt])=>({pt,toks:str.split('|').map(x=>{const[s,r,l,t]=x.split('~');const o={s};if(r)o.r=r;if(l)o.l=l;if(t)o.t=t;return o})}))});

const de=[
D('de-brot','Brot für alle','Padaria do vilarejo','A1',[
 ['Herr Brummel ist Bäcker in Mooswald.','O senhor Brummel é padeiro em Mooswald.'],
 ['Er steht jeden Tag sehr früh auf.','Ele se levanta muito cedo todos os dias.'],
 ['Um vier Uhr macht er das Brot.','Às quatro horas ele faz o pão.'],
 ['Mimi kommt um sieben Uhr in die Bäckerei.','Mimi chega à padaria às sete horas.'],
 ['„Guten Morgen! Ich möchte zwei Brötchen, bitte.“','“Bom dia! Eu queria dois pãezinhos, por favor.”'],
 ['Herr Brummel lacht und gibt ihr drei Brötchen.','O senhor Brummel ri e dá três pãezinhos para ela.'],
 ['„Eins ist für Pip“, sagt er.','“Um é para o Pip”, diz ele.'],
 ['Mimi bringt das Brötchen zu Pip.','Mimi leva o pãozinho até o Pip.'],
 ['Pip ist sehr froh, denn er hat Hunger.','Pip fica muito contente, porque está com fome.']],
 'herr:Herr:senhor|brummel:_name|mooswald:_name|mimi:_name|pip:_name|bäcker:Bäcker:padeiro|steht:aufstehen:levanta (aufstehen)|auf:aufstehen:(parte de aufstehen)|jeden:jeder:todo|tag:Tag:dia|früh:früh:cedo|um:um:às (hora)|vier:vier:quatro|uhr:Uhr:hora(s)|macht:machen:faz|das:der:o|brot:Brot:pão|kommt:kommen:vem, chega|sieben:sieben:sete|die:der:a|bäckerei:Bäckerei:padaria|guten:gut:bom|morgen:Morgen:manhã (Guten Morgen = bom dia)|möchte:mögen:gostaria, queria|zwei:zwei:dois|brötchen:Brötchen:pãozinho(s)|bitte:bitte:por favor|lacht:lachen:ri|gibt:geben:dá|ihr:sie:a ela, para ela|drei:drei:três|eins:ein:um|sagt:sagen:diz|er:er:ele|bringt:bringen:leva|zu:zu:até, para|froh:froh:contente|denn:denn:porque|hat:haben:tem|hunger:Hunger:fome'),
D('de-buch','Das verlorene Buch','Biblioteca da Ottilie','A1',[
 ['Ottilie hat eine große Bibliothek.','Ottilie tem uma biblioteca grande.'],
 ['Dort gibt es viele alte Bücher.','Lá há muitos livros antigos.'],
 ['Heute sucht sie ein rotes Buch.','Hoje ela procura um livro vermelho.'],
 ['Sie sucht oben und unten, aber sie findet es nicht.','Ela procura em cima e embaixo, mas não o encontra.'],
 ['Da kommt Pip in die Bibliothek.','Aí o Pip entra na biblioteca.'],
 ['„Was suchst du, Ottilie?“, fragt er.','“O que você está procurando, Ottilie?”, ele pergunta.'],
 ['„Mein rotes Buch. Hast du es gesehen?“','“Meu livro vermelho. Você o viu?”'],
 ['Pip denkt kurz nach und lacht.','Pip pensa um pouco e ri.'],
 ['„Es ist in deiner Tasche!“','“Está na sua bolsa!”'],
 ['Ottilie schaut nach. Das Buch ist wirklich da.','Ottilie olha. O livro está mesmo lá.']],
 'ottilie:_name|pip:_name|hat:haben:tem|eine:ein:uma|große:groß:grande|bibliothek:Bibliothek:biblioteca|dort:dort:lá|gibt:geben:há (es gibt)|es:es:(es gibt = há); o (livro)|viele:viel:muitos|alte:alt:antigos|bücher:Buch:livros|heute:heute:hoje|sucht:suchen:procura|sie:sie:ela|ein:ein:um|rotes:rot:vermelho|buch:Buch:livro|oben:oben:em cima|unten:unten:embaixo|aber:aber:mas|findet:finden:encontra|nicht:nicht:não|da:da:aí; lá|kommt:kommen:vem, entra|in:in:em, para dentro de|die:der:a|was:was:o que|suchst:suchen:procura|du:du:você|fragt:fragen:pergunta|er:er:ele|mein:mein:meu|hast:haben:tem (Hast du gesehen = você viu)|gesehen:sehen:visto|denkt:nachdenken:pensa (nachdenken)|kurz:kurz:um pouco, rápido|nach:nachdenken:(parte de nachdenken / nachschauen)|und:und:e|lacht:lachen:ri|ist:sein:está, é|deiner:dein:sua|tasche:Tasche:bolsa|schaut:nachschauen:olha, confere (nachschauen)|das:der:o|wirklich:wirklich:realmente, mesmo'),
D('de-regen','Regen im Wald','Chuva na floresta','A1',[
 ['Mimi und Pip gehen in den Wald.','Mimi e Pip vão para a floresta.'],
 ['Sie wollen Pilze suchen.','Eles querem procurar cogumelos.'],
 ['Plötzlich wird der Himmel grau.','De repente o céu fica cinza.'],
 ['Dann fängt es an zu regnen.','Então começa a chover.'],
 ['„Schnell, unter den großen Baum!“, ruft Mimi.','“Rápido, debaixo da árvore grande!”, grita Mimi.'],
 ['Unter dem Baum ist es trocken.','Debaixo da árvore está seco.'],
 ['Sie warten und hören den Regen.','Eles esperam e escutam a chuva.'],
 ['Nach einer Stunde scheint wieder die Sonne.','Depois de uma hora o sol volta a brilhar.'],
 ['Jetzt finden sie viele Pilze.','Agora eles encontram muitos cogumelos.'],
 ['„Der Regen war gut für uns“, sagt Pip.','“A chuva foi boa para nós”, diz Pip.']],
 'mimi:_name|pip:_name|gehen:gehen:vão|in:in:para (dentro de)|den:der:o, a|wald:Wald:floresta|sie:sie:eles|wollen:wollen:querem|pilze:Pilz:cogumelos|suchen:suchen:procurar|plötzlich:plötzlich:de repente|wird:werden:fica|der:der:o|himmel:Himmel:céu|grau:grau:cinza|dann:dann:então|fängt:anfangen:começa (anfangen)|es:es:(sujeito impessoal)|an:anfangen:(parte de anfangen)|zu:zu:a (antes do verbo)|regnen:regnen:chover|schnell:schnell:rápido|unter:unter:debaixo de|großen:groß:grande|baum:Baum:árvore|ruft:rufen:grita, chama|dem:der:o, a|ist:sein:está|trocken:trocken:seco|warten:warten:esperam|hören:hören:escutam|regen:Regen:chuva|nach:nach:depois de|einer:ein:uma|stunde:Stunde:hora|scheint:scheinen:brilha|wieder:wieder:de novo|die:der:o, a|sonne:Sonne:sol|jetzt:jetzt:agora|finden:finden:encontram|viele:viel:muitos|war:sein:foi, estava|gut:gut:bom, boa|für:für:para|uns:wir:nós|sagt:sagen:diz'),
D('de-markt','Auf dem Markt','Mercado de sábado','A1',[
 ['Am Samstag ist Markt in Mooswald.','No sábado tem feira em Mooswald.'],
 ['Mimi nimmt einen Korb und geht los.','Mimi pega uma cesta e sai.'],
 ['Auf dem Markt gibt es Äpfel, Käse und Blumen.','Na feira há maçãs, queijo e flores.'],
 ['„Was kosten die Äpfel?“, fragt Mimi.','“Quanto custam as maçãs?”, pergunta Mimi.'],
 ['„Ein Kilo kostet zwei Euro“, sagt die Frau.','“Um quilo custa dois euros”, diz a mulher.'],
 ['Mimi kauft ein Kilo Äpfel und ein Stück Käse.','Mimi compra um quilo de maçãs e um pedaço de queijo.'],
 ['Dann sieht sie gelbe Blumen.','Depois ela vê flores amarelas.'],
 ['Die Blumen sind für Ottilie, denn sie hat heute Geburtstag.','As flores são para a Ottilie, porque hoje é aniversário dela.'],
 ['Mit dem vollen Korb geht Mimi nach Hause.','Com a cesta cheia, Mimi vai para casa.']],
 'am:an:no (an + dem)|samstag:Samstag:sábado|ist:sein:é, tem|markt:Markt:feira, mercado|mooswald:_name|mimi:_name|ottilie:_name|nimmt:nehmen:pega|einen:ein:uma|korb:Korb:cesta|geht:gehen:vai|los:losgehen:(geht los = sai)|auf:auf:em, sobre|dem:der:o, a|gibt:geben:há (es gibt)|äpfel:Apfel:maçãs|käse:Käse:queijo|blumen:Blume:flores|was:was:quanto (was kosten = quanto custam)|kosten:kosten:custam|die:der:as, a|fragt:fragen:pergunta|ein:ein:um|kilo:Kilo:quilo|kostet:kosten:custa|euro:Euro:euros|sagt:sagen:diz|frau:Frau:mulher, senhora|kauft:kaufen:compra|stück:Stück:pedaço|sieht:sehen:vê|sie:sie:ela|gelbe:gelb:amarelas|sind:sein:são|für:für:para|denn:denn:porque|hat:haben:tem (Geburtstag haben = fazer aniversário)|heute:heute:hoje|geburtstag:Geburtstag:aniversário|mit:mit:com|vollen:voll:cheia|nach:nach:para (nach Hause = para casa)|hause:Haus:casa'),
D('de-zug','Der Nachtzug','Trem noturno','A2',[
 ['Herr Brummel fährt mit dem Nachtzug nach Wien.','O senhor Brummel viaja de trem noturno para Viena.'],
 ['Der Zug fährt um zehn Uhr abends ab.','O trem parte às dez da noite.'],
 ['Im Abteil sitzt schon eine alte Dame.','Na cabine já está sentada uma senhora idosa.'],
 ['Sie liest ein Buch und trinkt Tee.','Ela lê um livro e toma chá.'],
 ['„Fahren Sie auch nach Wien?“, fragt Herr Brummel.','“A senhora também vai para Viena?”, pergunta o senhor Brummel.'],
 ['„Ja, ich besuche meine Enkelin“, antwortet sie.','“Sim, vou visitar minha neta”, ela responde.'],
 ['Sie sprechen lange über Bücher und Musik.','Eles conversam muito tempo sobre livros e música.'],
 ['Später schläft Herr Brummel ein.','Mais tarde o senhor Brummel adormece.'],
 ['Als er aufwacht, sieht er die Berge.','Quando ele acorda, vê as montanhas.'],
 ['Die Dame lächelt: „Guten Morgen! Wir sind bald da.“','A senhora sorri: “Bom dia! Logo chegamos.”']],
 'herr:Herr:senhor|brummel:_name|wien:_name|fährt:fahren:viaja, vai; parte (abfahren)|mit:mit:com, de (meio de transporte)|dem:der:o|nachtzug:Nachtzug:trem noturno|nach:nach:para|der:der:o|zug:Zug:trem|um:um:às (hora)|zehn:zehn:dez|uhr:Uhr:hora(s)|abends:abends:à noite|ab:abfahren:(parte de abfahren)|im:in:no (in + dem)|abteil:Abteil:cabine do trem|sitzt:sitzen:está sentada|schon:schon:já|eine:ein:uma|alte:alt:idosa|dame:Dame:senhora|sie:sie:ela; (Sie) a senhora; eles|liest:lesen:lê|ein:ein:um|buch:Buch:livro|trinkt:trinken:bebe, toma|tee:Tee:chá|fahren:fahren:vai, viaja|auch:auch:também|fragt:fragen:pergunta|ja:ja:sim|ich:ich:eu|besuche:besuchen:visito, vou visitar|meine:mein:minha|enkelin:Enkelin:neta|antwortet:antworten:responde|sprechen:sprechen:falam, conversam|lange:lange:por muito tempo|über:über:sobre|bücher:Buch:livros|musik:Musik:música|später:später:mais tarde|schläft:einschlafen:adormece (einschlafen)|ein:ein:um; (parte de einschlafen)|als:als:quando|er:er:ele|aufwacht:aufwachen:acorda|sieht:sehen:vê|die:der:as, a|berge:Berg:montanhas|lächelt:lächeln:sorri|guten:gut:bom|morgen:Morgen:manhã (Guten Morgen = bom dia)|wir:wir:nós|sind:sein:estamos|bald:bald:logo|da:da:lá, aqui (da sein = chegar)'),
D('de-schnee','Schnee in Mooswald','Neve em Mooswald','A1',[
 ['Am Morgen ist alles weiß.','De manhã está tudo branco.'],
 ['In der Nacht ist viel Schnee gefallen.','À noite caiu muita neve.'],
 ['Pip öffnet die Tür und ruft: „Schnee!“','Pip abre a porta e grita: “Neve!”'],
 ['Er zieht seine warme Jacke an.','Ele veste o casaco quente.'],
 ['Draußen spielen schon Mimi und Ottilie.','Lá fora Mimi e Ottilie já estão brincando.'],
 ['Zusammen bauen sie einen großen Schneemann.','Juntos eles fazem um boneco de neve grande.'],
 ['Der Schneemann bekommt eine Karotte als Nase.','O boneco de neve ganha uma cenoura como nariz.'],
 ['Am Nachmittag ist es sehr kalt.','À tarde está muito frio.'],
 ['Herr Brummel ruft: „Kommt herein, es gibt heiße Schokolade!“','O senhor Brummel chama: “Entrem, tem chocolate quente!”'],
 ['Die Freunde trinken und lachen am Feuer.','Os amigos bebem e riem perto do fogo.']],
 'am:an:de, à (an + dem)|morgen:Morgen:manhã|ist:sein:está|alles:alle:tudo|weiß:weiß:branco|in:in:em|der:der:a, o|nacht:Nacht:noite|viel:viel:muita|schnee:Schnee:neve|gefallen:fallen:caído (ist gefallen = caiu)|pip:_name|mimi:_name|ottilie:_name|herr:Herr:senhor|brummel:_name|öffnet:öffnen:abre|die:der:a, os|tür:Tür:porta|ruft:rufen:grita, chama|er:er:ele|zieht:anziehen:veste (anziehen)|seine:sein:seu, sua|warme:warm:quente|jacke:Jacke:casaco|an:anziehen:(parte de anziehen)|draußen:draußen:lá fora|spielen:spielen:brincam|schon:schon:já|und:und:e|zusammen:zusammen:juntos|bauen:bauen:constroem, fazem|sie:sie:eles|einen:ein:um|großen:groß:grande|schneemann:Schneemann:boneco de neve|bekommt:bekommen:ganha, recebe|eine:ein:uma|karotte:Karotte:cenoura|als:als:como|nase:Nase:nariz|nachmittag:Nachmittag:tarde|es:es:(sujeito impessoal)|sehr:sehr:muito|kalt:kalt:frio|kommt:hereinkommen:entrem (hereinkommen)|herein:hereinkommen:(parte de hereinkommen)|gibt:geben:há, tem (es gibt)|heiße:heiß:quente|schokolade:Schokolade:chocolate|freunde:Freund:amigos|trinken:trinken:bebem|lachen:lachen:riem|feuer:Feuer:fogo, lareira')
];

const ja=[
J('ja-okashi','お菓子屋さん','Loja de doces','A1',[
 ['村~むら|に|小さい~ちいさい|お菓子屋~おかしや~お菓子屋~loja de doces|が|あります~~ある~há|。','Na vila há uma pequena loja de doces.'],
 ['ミミ~~_name|は|毎日~まいにち|そこ|へ|行きます~いきます~行く~vai|。','Mimi vai lá todos os dias.'],
 ['今日~きょう|は|赤い~あかい|飴~あめ~飴~bala|を|買いました~かいました~買う~comprou|。','Hoje ela comprou balas vermelhas.'],
 ['店~みせ|の|人~ひと|は|「|ありがとう|」|と|言いました~いいました~言う~disse|。','A pessoa da loja disse “obrigado”.'],
 ['ミミ~~_name|は|ピップ~~_name|に|飴~あめ~飴~bala|を|一つ~ひとつ|あげました~~あげる~deu|。','Mimi deu uma bala para o Pip.'],
 ['ピップ~~_name|は|「|甘い~あまい|！|美味しい~おいしい|！|」|と|言いました~いいました~言う~disse|。','Pip disse: “Doce! Gostoso!”'],
 ['二人~ふたり|は|笑いました~わらいました~笑う~riram|。','Os dois riram.']]),
J('ja-ame','雨の森','Chuva na floresta de cedros','A1',[
 ['朝~あさ|、|ミミ~~_name|と|ピップ~~_name|は|森~もり|へ|行きました~いきました~行く~foram|。','De manhã, Mimi e Pip foram para a floresta.'],
 ['森~もり|は|とても|静か~しずか|でした~~です~estava|。','A floresta estava muito silenciosa.'],
 ['でも|、|急に~きゅうに~急に~de repente|雨~あめ|が|降りました~ふりました~降る~caiu (chuva)|。','Mas, de repente, começou a chover.'],
 ['二人~ふたり|は|大きい~おおきい|木~き|の|下~した|に|入りました~はいりました~入る~entraram|。','Os dois entraram debaixo de uma árvore grande.'],
 ['木~き|の|下~した|は|乾いて~かわいて~乾く~seco|いました~~いる~estava|。','Debaixo da árvore estava seco.'],
 ['一時間~いちじかん~一時間~uma hora|後~ご~後~depois|、|雨~あめ|が|止みました~やみました~止む~parou|。','Uma hora depois, a chuva parou.'],
 ['空~そら|に|虹~にじ|が|見えました~みえました~見える~dava para ver|。','Dava para ver um arco-íris no céu.'],
 ['「|きれい|だ|ね|」|と|ピップ~~_name|が|言いました~いいました~言う~disse|。','“Que bonito, né?”, disse Pip.']]),
J('ja-densha','田んぼの電車','Trem pelos arrozais','A1',[
 ['オティリエ~~_name|は|電車~でんしゃ|で|町~まち|へ|行きます~いきます~行く~vai|。','Ottilie vai para a cidade de trem.'],
 ['窓~まど|から|田んぼ~たんぼ~田んぼ~arrozal|が|見えます~みえます~見える~dá para ver|。','Pela janela dá para ver os arrozais.'],
 ['田んぼ~たんぼ~田んぼ~arrozal|は|緑~みどり|で|、|とても|広い~ひろい|です|。','Os arrozais são verdes e muito amplos.'],
 ['隣~となり|に|小さい~ちいさい|子供~こども|が|座って~すわって~座る~sentado|います~~いる~está|。','Ao lado está sentada uma criança pequena.'],
 ['子供~こども|は|「|どこ|へ|行きます~いきます~行く~vai|か|」|と|聞きました~ききました~聞く~perguntou|。','A criança perguntou: “Para onde você vai?”'],
 ['「|本屋~ほんや|へ|行きます~いきます~行く~vou|。|新しい~あたらしい|本~ほん|を|買います~かいます~買う~compro|」','“Vou à livraria. Vou comprar livros novos.”'],
 ['子供~こども|は|「|いい|な|あ|」|と|言いました~いいました~言う~disse|。','A criança disse: “Que legal!”']]),
J('ja-onsen','山の温泉','Fonte termal na montanha','A2',[
 ['ブルンメル~~_name|先生~せんせい|は|山~やま|の|温泉~おんせん|が|好き~すき|です|。','O professor Brummel gosta das fontes termais da montanha.'],
 ['土曜日~どようび|に|、|みんな|で|温泉~おんせん|へ|行きました~いきました~行く~foram|。','No sábado, todos foram juntos à fonte termal.'],
 ['外~そと|は|寒かった~さむかった~寒い~estava frio|です|が|、|お湯~おゆ|は|熱かった~あつかった~熱い~estava quente|です|。','Lá fora estava frio, mas a água estava quente.'],
 ['ピップ~~_name|は|「|気持ち~きもち|いい|！|」|と|言いました~いいました~言う~disse|。','Pip disse: “Que gostoso!”'],
 ['空~そら|から|雪~ゆき|が|少し~すこし|降って~ふって~降る~caindo|きました~~くる~(começou a)|。','Do céu começou a cair um pouco de neve.'],
 ['ミミ~~_name|は|雪~ゆき|を|見て~みて~見る~olhando|、|笑いました~わらいました~笑う~riu|。','Mimi olhou a neve e riu.'],
 ['夜~よる|は|旅館~りょかん|で|美味しい~おいしい|ご飯~ごはん|を|食べました~たべました~食べる~comeram|。','À noite comeram uma comida gostosa na pousada.']]),
J('ja-hanami','桜の下で','Piquenique sob as cerejeiras','A1',[
 ['春~はる|に|なりました~~なる~chegou (ficou)|。','A primavera chegou.'],
 ['公園~こうえん|の|桜~さくら|が|咲きました~さきました~咲く~floresceram|。','As cerejeiras do parque floresceram.'],
 ['ミミ~~_name|は|お弁当~おべんとう~お弁当~marmita|を|作りました~つくりました~作る~fez|。','Mimi preparou marmitas.'],
 ['友達~ともだち|と|一緒~いっしょ|に|桜~さくら|の|下~した|で|食べました~たべました~食べる~comeram|。','Comeu com os amigos debaixo das cerejeiras.'],
 ['オティリエ~~_name|は|お茶~おちゃ|を|持って~もって~持つ~trazendo|きました~~くる~(trouxe)|。','Ottilie trouxe chá.'],
 ['花~はな|が|風~かぜ|で|少し~すこし|落ちます~おちます~落ちる~caem|。','As flores caem um pouco com o vento.'],
 ['「|来年~らいねん|も|また|来ましょう~きましょう~来る~vamos vir|」|と|みんな|が|言いました~いいました~言う~disseram|。','Todos disseram: “Vamos vir de novo no ano que vem.”']]),
J('ja-yuki','村の雪','Neve no vilarejo','A1',[
 ['朝~あさ|起きる~おきる|と|、|外~そと|は|真っ白~まっしろ|でした~~です~estava|。','Quando acordou de manhã, lá fora estava tudo branco.'],
 ['夜~よる|に|雪~ゆき|が|たくさん|降りました~ふりました~降る~caiu (neve)|。','À noite caiu muita neve.'],
 ['ピップ~~_name|は|暖かい~あたたかい|服~ふく|を|着ました~きました~着る~vestiu|。','Pip vestiu roupas quentes.'],
 ['ミミ~~_name|と|一緒~いっしょ|に|雪だるま~ゆきだるま~雪だるま~boneco de neve|を|作りました~つくりました~作る~fizeram|。','Junto com a Mimi, fez um boneco de neve.'],
 ['手~て|が|とても|冷たく~つめたく~冷たい~frio|なりました~~なる~ficou|。','As mãos ficaram muito frias.'],
 ['先生~せんせい|が|「|温かい~あたたかい|ココア~~ココア~chocolate quente|が|あります~~ある~tem|よ|」|と|呼びました~よびました~呼ぶ~chamou|。','O professor chamou: “Tem chocolate quente!”'],
 ['みんな|は|家~いえ|に|入って~はいって~入る~entrando|、|ココア~~ココア~chocolate quente|を|飲みました~のみました~飲む~beberam|。','Todos entraram em casa e beberam chocolate quente.']])
];
window.LIB={de,ja};
})();
