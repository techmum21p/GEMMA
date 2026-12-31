"""Build eval_data/triage_expanded_cases.json (synthetic barangay health center visits).

Labels are AI-authored from common danger signs and are NOT clinician-reviewed.
Row: level|category|age|sex|bp|temp|hr|spo2|chief complaint  (empty = not measured)
"""
import json
from pathlib import Path

ROWS = """
# respiratory
GREEN|respiratory|6|M||37.2|100|98|Sipon at konting ubo, dalawang araw na, masigla at naglalaro pa.
GREEN|respiratory|24|F|110/70|36.9|80|99|Baradong ilong at makati ang lalamunan mula kahapon.
GREEN|respiratory|45|M|124/80|37.0|78|98|Tuyong ubo tatlong araw na, walang lagnat at walang hirap sa paghinga.
YELLOW|respiratory|2|F||38.6|130|96|Ubo at lagnat tatlong araw na, medyo matamlay pero umiinom ng gatas.
YELLOW|respiratory|34|M|118/76|38.2|92|97|Ubo na may dilaw na plema at lagnat apat na araw na.
YELLOW|respiratory|52|M|130/84|37.6|88|96|Ubo mahigit tatlong linggo na, pinagpapawisan sa gabi at pumapayat.
YELLOW|respiratory|29|F|112/72|36.8|90|96|May hika, humuhuni ang dibdib pero nakakapagsalita ng buong pangungusap.
RED|respiratory|1|M||39.1|165|89|Mabilis ang paghinga, lumulubog ang dibdib at ayaw dumede.
RED|respiratory|8|F||37.1|140|88|Inaatake ng hika, hindi makapagsalita ng buo at nangingitim ang labi.
RED|respiratory|71|M|100/60|39.0|118|87|Matanda na may ubo at lagnat, hingal kahit nakaupo at nalilito.
RED|respiratory|39|F|120/80|39.4|124|90|Hirap huminga at masakit ang dibdib kapag humihinga, mataas ang lagnat.
RED|respiratory|0|F||36.0|170|90|Dalawang buwang sanggol, umuungol habang humihinga at tumitigil minsan ang hinga.
# cardiac and blood pressure
GREEN|hypertension|58|F|128/82|36.6|76|98|Kukuha lang ng maintenance na gamot sa altapresyon, walang nararamdaman.
GREEN|hypertension|49|M|134/86|36.7|80|98|Magpapa-check ng BP, walang sakit ng ulo o hilo.
YELLOW|hypertension|55|M|164/100|36.7|84|97|Medyo masakit ang batok, naubusan ng gamot sa altapresyon isang linggo na.
YELLOW|hypertension|63|F|172/104|36.5|82|97|Nagpa-check ng BP, walang ibang sintomas pero hindi umiinom ng gamot.
YELLOW|hypertension|41|F|156/98|36.8|78|99|Paulit-ulit na sakit ng ulo ngayong linggo, bago lang nalaman na mataas ang BP.
RED|hypertension|60|M|210/124|36.8|96|95|Matinding sakit ng ulo, nanlalabo ang paningin at nagsusuka.
RED|hypertension|68|F|196/118|36.6|100|94|Mataas ang BP, sumasakit ang dibdib at hinihingal.
YELLOW|hypertension|72|M|188/112|36.7|80|96|Walang nararamdaman pero napakataas ng BP kahit nagpahinga na at inulit.
RED|cardiac|66|M|90/60|36.4|48|93|Nahimatay kanina, nanghihina pa rin at mabagal ang pulso.
RED|cardiac|54|F|100/64|36.6|168|95|Biglang kumabog nang napakabilis ang puso, nahihilo at parang mawawalan ng malay.
RED|cardiac|74|F|150/90|36.7|112|88|Hindi makahiga dahil nalulunod ang pakiramdam, manas ang paa at hinihingal.
RED|cardiac|47|M|148/94|36.5|104|96|Mabigat ang dibdib habang naglalakad, hindi nawawala kahit nagpahinga ng kalahating oras.
YELLOW|cardiac|62|F|138/86|36.6|84|96|Unti-unting namamanas ang paa nitong dalawang linggo, walang hirap sa paghinga.
GREEN|cardiac|22|F|108/70|36.7|76|99|Saglit na kumirot ang dibdib kapag pinipindot, nagbuhat kahapon.
YELLOW|hypotension|78|F|88/56|36.5|92|96|Nahihilo kapag tumatayo, kaunti ang iniinom na tubig, gising at nakakausap.
GREEN|hypotension|19|F|96/62|36.6|72|99|Likas na mababa ang BP, magpapa-check lang, walang hilo.
# neurologic
RED|neurologic|59|M|170/100|36.7|88|97|Nakalihis ang bibig at hindi maigalaw ang kaliwang braso, isang oras pa lang.
RED|neurologic|70|F|160/94|36.6|80|97|Biglang nawala ang paningin sa isang mata at nabulol, bumalik na pagkatapos ng ilang minuto.
RED|neurologic|33|F|128/80|36.8|90|98|Biglaang pinakamatinding sakit ng ulo sa buong buhay, matigas ang leeg.
RED|neurologic|16|M|110/70|39.6|122|97|Mataas ang lagnat, matigas ang leeg, nasisilaw at inaantok nang husto.
RED|neurologic|23|M|120/80|36.8|96|98|Kinukumbulsyon nang mahigit limang minuto.
YELLOW|neurologic|2|M||39.0|132|98|Nangisay ng isang minuto dahil sa lagnat kanina, ngayon gising at umiiyak na.
GREEN|neurologic|31|F|114/74|36.7|74|99|Pananakit ng ulo pagkatapos magpuyat, nawawala sa pahinga.
YELLOW|neurologic|44|F|126/82|36.6|80|98|Pabalik-balik na matinding sakit ng ulo sa isang gilid na may pagsusuka, dati nang may migraine.
YELLOW|neurologic|65|M|134/84|36.6|76|98|Ilang buwan nang namamanhid ang dalawang paa, may diabetes.
# infection and fever
GREEN|infection|9|F||37.6|98|99|Sinat mula kagabi, kumakain at naglalaro pa.
YELLOW|dengue|11|M||39.2|108|98|Dalawang araw na mataas ang lagnat, masakit ang katawan at likod ng mata.
YELLOW|dengue|27|F|108/70|38.8|96|98|Apat na araw nang may lagnat at may pulang butlig sa braso, nakakainom ng tubig.
RED|dengue|13|F|86/60|37.0|128|96|Bumaba na ang lagnat pero masakit ang tiyan, sumusuka at malamig ang kamay at paa.
RED|dengue|35|M|100/80|38.0|116|97|Ika-limang araw ng lagnat, dumudugo ang gilagid at itim ang dumi.
YELLOW|infection|40|M|118/78|39.0|102|97|Lagnat at masakit ang binti tatlong araw na matapos lumusong sa baha.
RED|infection|46|M|92/58|39.4|120|94|Lumusong sa baha, ngayon naninilaw ang mata at halos hindi na umiihi.
RED|infection|0|M||38.4|172|96|Tatlong linggong sanggol na may lagnat at ayaw dumede.
RED|infection|80|F|86/50|38.9|126|91|Matandang biglang nalito, nilalagnat at nanlalamig ang balat.
YELLOW|infection|5|F||39.4|128|98|Lagnat tatlong araw at masakit ang tainga, umiiyak sa gabi.
YELLOW|infection|20|M|116/74|38.4|94|98|Namamaga ang tonsil, hirap lumunok ng pagkain pero nakakainom.
RED|infection|3|M||38.8|144|93|Maingay ang paghinga, naglalaway, ayaw lumunok at nakaupong nakayuko.
YELLOW|infection|7|M||38.0|100|99|May butlig na may tubig sa buong katawan, parang bulutong.
YELLOW|infection|2|F||39.0|124|98|Lagnat, ubo, mapulang mata at pantal na nagsimula sa mukha, hindi nabakunahan.
GREEN|infection|4|M||37.3|96|99|Maliliit na singaw sa bibig at butlig sa palad, kumakain pa rin ng malambot.
# gastrointestinal
GREEN|gastro|36|M|120/78|36.7|76|99|Sumakit ang sikmura matapos magkape, nawala na ngayon.
GREEN|gastro|28|F|110/72|36.8|78|99|Dalawang beses nagtae kahapon, nakakainom at nakakakain.
YELLOW|gastro|3|M||37.8|118|98|Limang beses nagtae at dalawang beses sumuka, umiinom pa at umiihi.
RED|gastro|1|F||38.0|168|96|Sunod-sunod ang pagtatae, lubog ang mata, walang luha at halos hindi magising.
RED|gastro|69|M|84/54|36.6|118|95|Matubig na dumi maghapon, sobrang hina at hindi na makatayo.
YELLOW|gastro|17|M|112/70|38.3|96|98|Sumasakit ang kanang ibabang bahagi ng tiyan mula kaninang umaga.
RED|gastro|25|M|110/70|39.0|116|97|Matigas ang tiyan, napakasakit sa kanang ibaba at ayaw magpagalaw.
RED|gastro|57|M|94/60|36.5|114|96|Nagsuka ng dugo dalawang beses ngayong umaga.
YELLOW|gastro|48|F|130/84|37.9|90|98|Pananakit sa kanang itaas ng tiyan pagkatapos kumain ng mamantika.
YELLOW|gastro|12|F||36.8|84|99|Isang linggo nang masakit ang tiyan at may nakitang bulate sa dumi.
YELLOW|gastro|43|M|122/80|36.7|80|98|Naninilaw ang mata at maitim ang ihi, nakakakain pa.
GREEN|gastro|67|F|128/80|36.5|74|98|Tatlong araw nang hindi nakakadumi, walang sakit ng tiyan o pagsusuka.
YELLOW|gastro|61|M|126/82|36.6|82|98|May dugo sa dumi paminsan-minsan at pumapayat.
# maternal and reproductive (pregnant cases say so)
GREEN|maternal|24|F|108/68|36.7|84|99|Buntis ng 20 linggo, prenatal check-up lang, gumagalaw ang baby.
GREEN|maternal|31|F|112/72|36.6|82|99|Buntis ng 10 linggo, pagduduwal sa umaga pero nakakakain.
YELLOW|maternal|27|F|142/92|36.8|88|98|Buntis ng 32 linggo, mataas ang BP sa check-up, walang sakit ng ulo.
RED|maternal|29|F|168/112|36.8|96|97|Buntis ng 34 linggo, matindi ang sakit ng ulo at nanlalabo ang paningin.
RED|maternal|33|F|90/58|36.6|120|97|Buntis ng 30 linggo, biglang dinudugo nang marami.
RED|maternal|22|F|92/60|37.0|112|98|Dalawang buwang hindi dinatnan, matinding sakit sa isang gilid ng puson at nahihilo.
RED|maternal|35|F|118/76|37.1|94|98|Buntis ng 36 linggo, hindi na maramdamang gumagalaw ang baby mula kahapon.
RED|maternal|26|F|116/74|36.9|90|99|Buntis ng 33 linggo, pumutok na ang panubigan at may paghilab.
RED|maternal|38|F|88/50|36.7|130|95|Nanganak kahapon sa bahay, tuloy-tuloy ang malakas na pagdurugo.
RED|maternal|30|F|108/70|39.3|118|97|Limang araw matapos manganak, mataas ang lagnat at mabaho ang lumalabas.
YELLOW|maternal|25|F|110/70|38.2|96|98|Nagpapasuso, namumula at masakit ang isang suso na may lagnat.
YELLOW|maternal|28|F|114/72|37.0|82|99|Buntis ng 16 linggo, mahapdi ang pag-ihi.
GREEN|reproductive|21|F|106/68|36.6|76|99|Masakit ang puson sa unang araw ng regla, tulad ng dati.
YELLOW|reproductive|34|F|112/74|36.8|78|99|Mabaho at makating discharge isang linggo na.
# metabolic
RED|metabolic|52|M|130/80|36.2|108|97|May diabetes, pinagpapawisan, nanginginig at hindi na makausap nang maayos.
RED|metabolic|18|F|98/62|37.0|124|96|May diabetes, sumusuka, malalim ang paghinga at amoy prutas ang hininga.
YELLOW|metabolic|56|F|136/86|36.7|82|98|Laging nauuhaw at madalas umihi, mataas ang sugar sa check kanina.
GREEN|metabolic|60|M|126/80|36.6|74|98|May diabetes, kukuha lang ng gamot, maayos ang pakiramdam.
YELLOW|metabolic|64|F|140/88|37.4|86|97|May diabetes, may sugat sa paa na namumula at hindi gumagaling.
YELLOW|metabolic|38|F|118/76|36.6|104|98|Pumapayat kahit malakas kumain, kumakabog ang dibdib at may bukol sa leeg.
# injuries, bites, poisoning
GREEN|injury|10|M||36.7|88|99|Maliit na gasgas sa tuhod mula sa pagkadapa, tumigil na ang dugo.
GREEN|injury|37|M|122/80|36.6|78|99|Natapilok, bahagyang masakit ang bukong-bukong pero nakakalakad.
YELLOW|injury|50|M|128/82|36.7|86|98|Nahiwa ng itak ang kamay, malalim pero napigil ang pagdurugo sa pagdiin.
YELLOW|injury|72|F|138/84|36.6|88|97|Nadulas, hindi makatapak at namamaga ang pulso at balakang ang sakit.
RED|injury|26|M|90/60|36.4|128|95|Nasaksak sa tiyan.
RED|injury|19|M|130/85|36.7|60|97|Naaksidente sa motor, nabagok ang ulo, nawalan ng malay at nagsusuka.
RED|injury|3|F||36.8|150|96|Nabuhusan ng kumukulong tubig ang dibdib, tiyan at braso.
YELLOW|injury|30|F|116/74|36.7|88|99|Napaso ng mantika ang braso, may paltos na kasinlaki ng palad.
RED|injury|42|M|110/70|36.6|100|94|Nakuryente habang nag-aayos ng kawad, may paso sa kamay at nahimatay.
RED|injury|6|M||36.0|60|80|Nalunod sa ilog, nailigtas, umuubo at inaantok.
YELLOW|bite|8|F||36.8|92|99|Kinagat ng aso sa binti, dumugo, hindi bakunado ang aso.
YELLOW|bite|45|F|124/80|36.7|80|99|Kalmot ng pusa sa kamay kahapon.
RED|bite|32|M|100/60|36.8|112|96|Natuklaw ng ahas sa paa, namamaga at bumibigat ang talukap ng mata.
RED|bite|55|F|80/50|36.6|130|90|Kinagat ng putakti, namamaga ang labi at hirap huminga.
RED|poisoning|2|M||36.6|110|97|Nakainom ng gaas na nasa bote ng softdrinks.
RED|poisoning|40|M|100/60|36.3|56|90|Nag-spray ng pestisidyo, ngayon naglalaway, pinagpapawisan at hirap huminga.
RED|poisoning|15|F|110/70|36.7|92|98|Uminom ng maraming tableta nang sabay-sabay dalawang oras na ang nakalipas.
# skin, eye, ear, mouth
GREEN|skin|14|M||36.6|78|99|Makating buni sa braso dalawang linggo na.
GREEN|skin|5|F||36.7|90|99|Kuto at pangangati ng anit.
GREEN|skin|23|F|108/70|36.6|74|99|Taghiyawat sa mukha.
YELLOW|skin|7|M||37.4|96|99|Makating sugat-sugat na kumakalat, buong pamilya nangangati sa gabi.
YELLOW|skin|58|M|132/84|38.4|98|97|Namumula, mainit at kumakalat ang pamamaga sa binti.
YELLOW|skin|47|F|126/80|37.0|80|99|Mga patse sa balat na walang pakiramdam, ilang buwan na.
RED|skin|29|M|96/60|39.0|118|94|Matapos uminom ng gamot, nagbabalat ang balat at may sugat sa bibig at mata.
GREEN|eye|33|F|114/72|36.6|76|99|Mapulang mata na may muta, malinaw pa ang paningin.
YELLOW|eye|51|M|130/82|36.7|80|98|Unti-unting lumalabo ang paningin nitong ilang buwan.
RED|eye|48|M|140/88|36.7|88|98|Natalsikan ng kemikal ang mata at hindi makadilat.
GREEN|ear|12|M||36.7|84|99|Parang barado ang tainga matapos maligo, walang sakit.
GREEN|dental|44|F|124/80|36.8|78|99|Sumasakit ang bulok na ngipin, walang pamamaga.
YELLOW|dental|39|M|128/84|38.2|94|98|Namamaga ang pisngi dahil sa ngipin at may lagnat.
# musculoskeletal, urinary, mental health, routine, nutrition
GREEN|musculoskeletal|53|M|126/82|36.6|76|98|Pananakit ng likod matapos mag-ani, nakakagalaw.
GREEN|musculoskeletal|68|F|132/80|36.5|74|98|Matagal nang masakit ang tuhod tuwing umaga.
YELLOW|musculoskeletal|46|M|134/86|37.8|90|98|Biglang namaga at namula ang hinlalaki ng paa, sobrang sakit.
YELLOW|urinary|26|F|110/70|37.8|88|99|Mahapdi at madalas umihi dalawang araw na.
YELLOW|urinary|49|M|150/94|36.7|92|98|Matinding sakit sa tagiliran na gumuguhit pababa at may dugo sa ihi.
RED|urinary|75|M|146/90|37.2|108|97|Hindi makaihi mula pa kahapon, namamaga at napakasakit ng puson.
RED|mental_health|24|M|122/80|36.7|92|99|Sinabing gusto nang magpakamatay at may nakahandang lubid.
YELLOW|mental_health|36|F|118/76|36.6|84|99|Ilang linggo nang hindi makatulog, walang gana at laging umiiyak, walang balak saktan ang sarili.
GREEN|routine|0|M||36.8|130|99|Sanggol na anim na linggo, magpapabakuna, maayos dumede.
GREEN|routine|18|M|116/74|36.6|72|99|Kukuha ng medical certificate para sa trabaho.
GREEN|routine|29|F|110/70|36.7|76|99|Magpapakonsulta tungkol sa family planning.
YELLOW|nutrition|2|M||36.8|116|98|Napakapayat, hindi tumataas ang timbang, pero alerto at kumakain.
RED|nutrition|1|F||35.4|160|94|Sobrang payat at manas ang dalawang paa, matamlay at ayaw kumain.
GREEN|nutrition|8|M||36.6|86|99|Magpapatimbang at kukuha ng bitamina at pampurga.
# English and mixed phrasing
RED|cardiac|63|M|158/96|36.6|110|92|Crushing chest pain for 20 minutes, sweating heavily.
YELLOW|respiratory|26|M|118/78|38.5|96|97|Fever and productive cough for five days.
GREEN|respiratory|40|F|120/80|36.8|76|99|Mild sore throat since this morning.
RED|bite|9|M||37.0|118|97|Kinagat ng aso sa mukha at leeg, maraming malalim na sugat.
YELLOW|injury|11|F||36.8|92|99|Nakatapak ng kalawanging pako sa paa.
"""


def build() -> list[dict]:
    cases = []
    for line in ROWS.strip().splitlines():
        if line.startswith("#"):
            continue
        level, category, age, sex, bp, temp, hr, spo2, complaint = line.split("|")
        cases.append({
            "id": f"x{len(cases) + 1:03d}-{category}", "category": category,
            "chief_complaint": complaint, "age": int(age), "sex": sex, "bp": bp or None,
            "temperature": temp or None, "heart_rate": int(hr) if hr else None,
            "spo2": int(spo2) if spo2 else None, "expected_level": level, "signed_off": False,
        })
    return cases


if __name__ == "__main__":
    out = Path(__file__).parent / "eval_data" / "triage_expanded_cases.json"
    out.write_text(json.dumps(build(), indent=1, ensure_ascii=False), encoding="utf-8")
