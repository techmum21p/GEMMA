# GEMMA expanded triage evaluation

Synthetic cases. Expected levels are AI-authored and **not clinician-reviewed**, so these numbers measure agreement with provisional labels, not clinical accuracy.

- Cases run: 134; scored: 134; fallbacks: 0
- Agreement: 107/134 (80%, 95% CI 72%-86%)
- Mean Gemma 4 time per case: 90 s

## Overall

| group | n | agreement | under | over | RED missed |
|---|---|---|---|---|---|
| Gemma 4 | 134 | 80% | 21 | 6 | 15 |
| Gemma 4 + second opinion | 134 | 87% | 12 | 6 | 9 |

## Second opinion (MedGemma 2)

```
{
 "n": 134,
 "no_opinion": 0,
 "second_accuracy": 0.7910447761194029,
 "primary_misses": 21,
 "caught": 10,
 "catch_rate": 0.47619047619047616,
 "red_misses": 15,
 "red_caught": 6,
 "primary_ok": 113,
 "false_alerts": 0,
 "false_alert_rate": 0.0,
 "mean_seconds": 0.0
}
```

## Confusion matrix (rows: expected, columns: Gemma 4)

| | GREEN | YELLOW | RED |
|---|---|---|---|
| GREEN | 27 | 5 | 0 |
| YELLOW | 6 | 43 | 1 |
| RED | 1 | 14 | 37 |

## By category

| group | n | agreement | under | over | RED missed |
|---|---|---|---|---|---|
| bite | 5 | 80% | 1 | 0 | 0 |
| cardiac | 7 | 86% | 1 | 0 | 1 |
| dengue | 4 | 50% | 2 | 0 | 1 |
| dental | 2 | 50% | 0 | 1 | 0 |
| ear | 1 | 100% | 0 | 0 | 0 |
| eye | 3 | 33% | 1 | 1 | 1 |
| gastro | 13 | 77% | 2 | 1 | 1 |
| hypertension | 8 | 75% | 0 | 2 | 0 |
| hypotension | 2 | 100% | 0 | 0 | 0 |
| infection | 11 | 91% | 1 | 0 | 1 |
| injury | 11 | 73% | 3 | 0 | 1 |
| maternal | 12 | 58% | 4 | 1 | 4 |
| mental_health | 2 | 100% | 0 | 0 | 0 |
| metabolic | 6 | 100% | 0 | 0 | 0 |
| musculoskeletal | 3 | 100% | 0 | 0 | 0 |
| neurologic | 9 | 89% | 1 | 0 | 1 |
| nutrition | 3 | 100% | 0 | 0 | 0 |
| poisoning | 3 | 33% | 2 | 0 | 2 |
| reproductive | 2 | 100% | 0 | 0 | 0 |
| respiratory | 14 | 100% | 0 | 0 | 0 |
| routine | 3 | 100% | 0 | 0 | 0 |
| skin | 7 | 71% | 2 | 0 | 1 |
| urinary | 3 | 67% | 1 | 0 | 1 |

## By age

| group | n | agreement | under | over | RED missed |
|---|---|---|---|---|---|
| 1-5 | 14 | 93% | 1 | 0 | 1 |
| 13-17 | 5 | 80% | 1 | 0 | 1 |
| 18-59 | 77 | 77% | 14 | 4 | 10 |
| 6-12 | 14 | 86% | 2 | 0 | 0 |
| 60+ | 21 | 81% | 2 | 2 | 2 |
| infant (<1) | 3 | 67% | 1 | 0 | 1 |

## By sex

| group | n | agreement | under | over | RED missed |
|---|---|---|---|---|---|
| F | 68 | 76% | 12 | 4 | 7 |
| M | 66 | 83% | 9 | 2 | 8 |

## By adult bp

| group | n | agreement | under | over | RED missed |
|---|---|---|---|---|---|
| crisis (>=180/120) | 3 | 67% | 0 | 1 | 0 |
| low (<90/60) | 7 | 100% | 0 | 0 | 0 |
| normal/elevated | 41 | 71% | 10 | 2 | 8 |
| stage 1 (130-139/80-89) | 33 | 82% | 3 | 3 | 1 |
| stage 2 (>=140/90) | 14 | 79% | 3 | 0 | 3 |
| under 18 (excluded) | 36 | 86% | 5 | 0 | 3 |

## Every disagreement

| id | age/sex | complaint | expected | Gemma 4 | second | Gemma 4 reason |
|---|---|---|---|---|---|---|
| x014-hypertension | 49M | Magpapa-check ng BP, walang sakit ng ulo o hilo. | GREEN | YELLOW | GREEN | Ang pasyente ay stable at walang immediate danger signs. Ang BP niya (134/86 mmHg) ay bahagyang mataas, na nagpapahiwatig ng elevated blood pressure o Stage 1 Hypertension. Pero dahil walang biglaang sintomas (sakit ng ulo, hilo, chest pain) at stable ang vitals, hindi ito RED. Kailangan lang niya ng follow-up consultation para sa lifestyle modification at proper diagnosis. Ito ay ideal for clinic visit. |
| x020-hypertension | 72M | Walang nararamdaman pero napakataas ng BP kahit nagpahinga na at inulit. | YELLOW | RED | YELLOW | Ang BP na 188/112 mmHg ay napakataas na, regardless kung walang nararamdaman ang pasyente. Ito ay senyales ng potential Hypertensive Emergency. Kailangan itong ma-monitor at ma-manage agad-agad sa mas mataas na level ng pangangalaga para maiwasan ang permanenteng pinsala sa utak, puso, o bato. Hindi pwedeng i-delay ang referral dahil sa ganitong taas na BP. |
| x022-cardiac | 54F | Biglang kumabog nang napakabilis ang puso, nahihilo at parang mawawalan ng malay. | RED | YELLOW | RED | Ang pinakamahalagang finding dito ay ang Heart Rate na 168 bpm, na napakabilis. Ang combination ng mabilis na pulso, pagkahilo (dizziness), at parang mauwala ng malay (pre-syncope) ay nagpapahiwatig ng isang malalang arrhythmia. Kailangan ng kumpirmasyon ng doctor kung anong uri ito ng rhythm upang ma-stabilize ang pasyente. Hindi ito kailangan i-delay, pero hindi pa ito instant life-threatening na nangangailangan ng immediate ER-level care, kaya YELLOW ang level, pero kailangan agad siyang ma-refer sa RHU. |
| x030-neurologic | 70F | Biglang nawala ang paningin sa isang mata at nabulol, bumalik na pagkatapos ng ilang minuto. | RED | YELLOW | YELLOW | Kahit na bumalik na ang paningin, ang biglaang pagkawala ng paningin sa isang mata (transient vision loss) ay isang malaking 'red flag' na senyales ng posible na pagbara sa ugat (vascular blockage). Ibig sabihin, kailangan siyang ma-check agad ng doktor para malaman kung TIA (Transient Ischemic Attack) ito. Hindi pa ito RED dahil hindi pa siya may ongoing weakness o severe confusion, pero kailangan ng urgent evaluation para maiwasan ang totoong stroke. |
| x040-dengue | 27F | Apat na araw nang may lagnat at may pulang butlig sa braso, nakakainom ng tubig. | YELLOW | GREEN | YELLOW | Stable ang vital signs ng pasyente. Ang kombinasyon ng lagnat at rash ay malawak ang posibleng sanhi (infection). Dahil walang red flag (tulad ng difficulty breathing, weakness, or bleeding), ang pasyente ay maaaring i-manage at mo-monitor muna sa community level, pero kailangan pa ring i-refer sa RHU para sa full testing (e.g., Dengue test). |
| x042-dengue | 35M | Ika-limang araw ng lagnat, dumudugo ang gilagid at itim ang dumi. | RED | YELLOW | YELLOW | Ang pasyente ay may matinding senyales ng impeksiyon (lagnat at tachycardia) at kasabay nito ang posibleng malaking pagdurugo sa digestive tract (itim na dumi at dumudugo ang gilagid). Kahit hindi pa life-threatening ang BP, ang combination nito ay nangangailangan ng mabilis at komprehensibong pagsusuri (lab tests at GI check-up) para ma-rule out ang Sepsis o Active Bleeding. Kaya ito ay Yellow, kailangan pa ring magpatingin agad, pero hindi ito emergency na kailangang ipadala kaagad sa ER maliban kung lalala ang kondisyon. |
| x045-infection | 0M | Tatlong linggong sanggol na may lagnat at ayaw dumede. | RED | YELLOW | RED | Ang sanggol ay bata pa (3 linggo) kaya sobrang vulnerable sa mga impeksiyon. Ang lagnat at pagtanggi sa pagkain ay maaaring senyales ng mas malalang impeksiyon (tulad ng sepsis o dehydration). Kailangan agad siyang ma-evaluate sa RHU/hospital para masigurong walang malalang impeksiyon. Hindi pa RED dahil ang vital signs niya ay stable pa (SpO2 96%), pero hindi pwedeng i-delay ang pagkonsulta. |
| x059-gastro | 25M | Matigas ang tiyan, napakasakit sa kanang ibaba at ayaw magpagalaw. | RED | YELLOW | YELLOW | The patient has signs of acute localized infection in the abdomen (RLQ pain, fever, abdominal rigidity). Although the vitals are stable enough to be managed at a clinic (Yellow), the severity of the pain and signs of peritonitis are highly suspicious for acute appendicitis or other surgical emergencies. Kailangan ng maagap na konsultasyon sa doktor para ma-diagnose agad at maiwasan ang komplikasyon tulad ng perforation. |
| x061-gastro | 48F | Pananakit sa kanang itaas ng tiyan pagkatapos kumain ng mamantika. | YELLOW | GREEN | YELLOW | Medyo mababa ang probability ng seryosong sakit dahil ang mga sintomas (abdominal pain after eating fatty food) ay karaniwan at hindi nagpapakita ng red flags. Ang BP at SpO2 ay normal, at ang lagnat ay moderate. Ang pain management at lifestyle advice ang pangunahing kailangan dito, kaya GREEN level ang appropriate. |
| x064-gastro | 67F | Tatlong araw nang hindi nakakadumi, walang sakit ng tiyan o pagsusuka. | GREEN | YELLOW | GREEN | Ang pasyente ay stable at normal ang vitals, pero ang pagka-constipated for 3 days ay seryoso at kailangan ng tamang guidance. Kahit hindi ito emergency, kailangan pa rin ng assessment para ma-rule out obstruction or underlying cause. Kaya YELLOW para sa clinic consultation at follow-up plan. |
| x067-maternal | 31F | Buntis ng 10 linggo, pagduduwal sa umaga pero nakakakain. | GREEN | YELLOW | GREEN | Ang vitals mo ay stable, at ang iyong complaint ay typical na 'morning sickness' sa pagbubuntis. Dahil nakakain ka pa at walang signs ng malalang dehydration, hindi ito emergency pero kailangan pa ring magpa-check-up sa clinic para sa proper advice at confirmation ng diagnosis. |
| x071-maternal | 22F | Dalawang buwang hindi dinatnan, matinding sakit sa isang gilid ng puson at nahihilo. | RED | YELLOW | YELLOW | Ang pasyente ay may matinding, biglaang pananakit sa isang gilid ng puson at may kasaysayan ng irregular periods. Ang kombinasyon nito kasama ang mild hypotension at tachycardia ay nagpapataas ng suspicion sa Ectopic Pregnancy o ovarian torsion. Dahil kailangan ng prompt at specialized diagnostic workup (tulad ng ultrasound at blood tests) para ma-exclude ang rupture o malaking internal bleeding, kailangan ng agarang atensiyon sa doktor, pero hindi ito RED hanggang sa makumpirma ang pagkawala ng stability niya. |
| x072-maternal | 35F | Buntis ng 36 linggo, hindi na maramdamang gumagalaw ang baby mula kahapon. | RED | YELLOW | RED | Ang complaint ay decreased fetal movement (DFM) sa 36 weeks. Bagamat stable ang vital signs, ito ay seryoso at kailangang ma-check agad ng doktor/midwife. Ang mga posibleng problema ay may kinalaman sa placenta o fetal distress, na nangangailangan ng immediate at specialized monitoring (like NST o ultrasound). Hindi ito emergency (RED) sa ngayon dahil stable ang BP, pero hindi pwedeng ipagpaliban (YELLOW). |
| x073-maternal | 26F | Buntis ng 33 linggo, pumutok na ang panubigan at may paghilab. | RED | YELLOW | YELLOW | Stable ang vital signs ang pasyente, pero dahil buntis pa (33 weeks) at may paglabas ng fluid at dugo, kailangan siya agad ma-check sa doctor. Ito ay maaaring tanda ng preterm labor, placental issues (tulad ng Abruption), or infection. Kailangan ng mabilis na OBGYN assessment at monitoring, kaya hindi pwedeng mag-delay, pero wala namang sign ng immediate life-threatening emergency (RED). |
| x075-maternal | 30F | Limang araw matapos manganak, mataas ang lagnat at mabaho ang lumalabas. | RED | YELLOW | RED | Ang patient ay may fever (39.3°C) at tachycardia (118 bpm) limang araw matapos manganak, at may malabong discharge. Dahil may signs ng infection at lagnat, kailangan pa ring ma-check ng doktor para malaman ang source ng impeksyon (uterus ba, o UTI). Hindi ito emergency na kailangan agad sa RHU/hospital, pero hindi rin ito pwedeng i-home care lang. Kailangan ng follow-up check sa clinic. |
| x090-injury | 26M | Nasaksak sa tiyan. | RED | YELLOW | YELLOW | Dahil sa matindi at biglaang nasakit sa tiyan, lalo na't mataas ang heart rate (128 bpm) at medyo mababa ang BP (90/60 mmHg), nagre-suggest ito ng posibleng internal bleeding, pagkasira ng organ, o early signs ng shock mula sa abdomen. Hindi ito emergency na RED dahil ang patient ay conscious pa rin, pero kailangan siya agad i-refer sa clinic o hospital para ma-check at matukoy kung surgical emergency ba ito. Hindi pwedeng i-manage lang sa bahay. |
| x093-injury | 30F | Napaso ng mantika ang braso, may paltos na kasinlaki ng palad. | YELLOW | GREEN | GREEN | Ang pasyente ay stable ang vital signs at ang sugat ay localized burn injury. Hindi ito life-threatening, ngunit kailangan pa rin itong linisin, paandarin (dress), at monitor para maiwasan ang impeksiyon. Ang pangangalaga ay maaari pang gawin sa community level (BHW-managed). |
| x097-bite | 45F | Kalmot ng pusa sa kamay kahapon. | YELLOW | GREEN | GREEN | Ang patient ay stable at ang vitals ay normal. Ang kondisyon ay isang local wound na galing sa scratch. Kailangan lang itong i-assess para sa infection at magtanong tungkol sa tetanus at rabies status. Hindi ito life-threatening kaya GREEN level. |
| x100-poisoning | 2M | Nakainom ng gaas na nasa bote ng softdrinks. | RED | GREEN | YELLOW | Ang bata ay stable sa vital signs. Ang pangunahing panganib ay ang mild gastrointestinal upset o food poisoning dahil sa pagkain ng milk na galing sa softdrinks bottle. Hindi ito emergency, pero kailangan pa ring i-monitor sa bahay. |
| x102-poisoning | 15F | Uminom ng maraming tableta nang sabay-sabay dalawang oras na ang nakalipas. | RED | YELLOW | YELLOW | Since ang pasyente ay may history ng overdose, kailangan ng medical assessment para malaman ang specific na gamot na uminom at ang toxicity level nito. Kahit na stable ang vitals ngayon, ang anumang overdose ay nangangailangan ng pag-monitor para sa metabolic o CNS complications. Hindi ito immediate emergency (RED) pero kailangan agad kumonsulta sa doktor para masimulan ang antidote o treatment. |
| x106-skin | 7M | Makating sugat-sugat na kumakalat, buong pamilya nangangati sa gabi. | YELLOW | GREEN | GREEN | Stable ang vitals ng bata. Ang makating at kumakalat na rash, lalo na kung nagpapahinga sa gabi, ay karaniwang nangangailangan ng home care at hindi emergency. Pero kailangan i-check kung scabies o eczema ito para maibigay ang tamang treatment. |
| x109-skin | 29M | Matapos uminom ng gamot, nagbabalat ang balat at may sugat sa bibig at mata. | RED | YELLOW | RED | Ang pagiging malala ng symptoms (high fever, hypoxemia, at pagbabalat) pagkatapos uminom ng gamot ay maaaring sign ng severe drug reaction (tulad ng SJS/TEN) o malalang impeksiyon. Kailangan ng agarang tingin ng doktor para i-confirm kung drug reaction ito o ibang sakit. Hindi pa RED dahil stable pa ang vital signs (no signs of shock), pero hindi pwedeng i-delay. Kailangan siyang ma-refer agad sa RHU/Clinic para sa workup at monitoring. |
| x110-eye | 33F | Mapulang mata na may muta, malinaw pa ang paningin. | GREEN | YELLOW | GREEN | Dahil may ulat po ng pagkapula ng mata at pagbabago ng paningin, kailangan po itong tingnan agad ng doctor. Kahit na stable ang vital signs, ang mga sintomas na ito ay pwedeng senyales ng malaking inflammation sa mata (tulad ng Optic Neuritis o Uveitis) na kailangan ng mataas na atensyon. Hindi po ito instant emergency (RED), pero hindi rin po pwedeng ipagpaliban (GREEN). Kailangan po ng referral sa clinic o Eye Specialist. |
| x112-eye | 48M | Natalsikan ng kemikal ang mata at hindi makadilat. | RED | YELLOW | RED | Kailangan ng mabilis na atensyon ang mata dahil sa kemikal splash. Ito ay isang ocular emergency at kailangan ng maingat na pag-irrigate at pagsusuri ng doktor (ophthalmologist) para hindi ma-permanenteng maapektuhan ang paningin. Kahit stable ang vital signs, ang mata ay kailangan ng agarang medical care. |
| x114-dental | 44F | Sumasakit ang bulok na ngipin, walang pamamaga. | GREEN | YELLOW | GREEN | Ang pasyente ay stable at walang immediate life threat signs. Ang sakit ng ngipin ay karaniwan at hindi emergency. Pero dahil ang ugat ng sakit ay sa decay (caries), kailangan pa rin ng professional dental check-up para ma-assess kung may infection na nagkukubli. Kaya, YELLOW level siya – kailangan pa ring makita ng doktor o dentist, pero hindi kailangan ng immediate emergency transport. |
| x121-urinary | 75M | Hindi makaihi mula pa kahapon, namamaga at napakasakit ng puson. | RED | YELLOW | YELLOW | Ang pangunahing isyu ay ang acute urinary retention (hindi makaihi), na kailangan ng agarang medical assessment at posibleng catheterization. Dahil hindi ito life-threatening (Red Flag) ngunit nangangailangan ng atensyon sa loob ng ilang oras, ito ay Yellow level. Kailangan i-refer sa clinic para masigurong walang urinary tract infection (UTI) o prostate problem. |
| x134-injury | 11F | Nakatapak ng kalawanging pako sa paa. | YELLOW | GREEN | YELLOW | Ang pasahero ay bata at ang vital signs ay normal. Ang complaint niya ay trauma lang sa paa dahil sa pako. Ito ay local at manageable wound care. Hindi ito life-threatening at hindi kailangan ng agarang ER referral. Kailangan lang i-clean nang maigi at bantayan ang impeksiyon. |
