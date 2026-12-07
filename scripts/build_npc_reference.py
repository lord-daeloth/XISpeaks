"""Build the curated casting reference; game-model defaults remain separate."""
import json
from pathlib import Path
from urllib.parse import quote
ROOT=Path(__file__).resolve().parents[1]
ASSOC=json.loads((ROOT/'data/npc_associations.json').read_text())['associations']
COMP='https://ffcompendium.com/h/ff11characters.shtml'
OFFICIAL='https://na.finalfantasy.com/en/titles/finalfantasy11/'
BASTOK='https://www.playonline.com/ff11us/guide/development/vt2/04/re11_2.html'
WIND='https://ffxiclopedia.fandom.com/wiki/Doll_of_the_Dead/Plot_Details'
SANDY='https://ffxiclopedia.fandom.com/wiki/Aht_Urhgan_Mission_5%3A_Confessions_of_Royalty/Plot_Details'
NEAR='https://ffx.sakura.ne.jp/ff11/npc.html'
# Name | storyline | short factual role | optional editorial casting direction
ROWS='''Halver|San d'Oria|Royal court official.|Formal, clipped, patiently authoritative.
Trion|San d'Oria|San d'Orian prince.|Direct, martial confidence.
Pieuje|San d'Oria|San d'Orian prince.|Measured, diplomatic delivery.
Curilla|San d'Oria|San d'Orian general.|Clear, disciplined command.
Rahal|San d'Oria|Royal knight.|Steady, experienced delivery.
Claidie|San d'Oria|Royal princess.|Warmth with courtly diction.
Destin|San d'Oria|San d'Orian monarch.|Older, restrained authority.
Volker|Bastok|Mythril Musketeer captain.|Practical military authority.
Ayame|Bastok|Samurai and Mythril Musketeer.|Precise, composed resolve.
Naji|Bastok|Mythril Musketeer.|Conversational, energetic.
Iron Eater|Bastok|Mythril Musketeer.|Grounded and deliberate.
Cid|Bastok|Bastokan engineer.|Warm, enthusiastic, practical.
Cornelia|Bastok|President's daughter.|Earnest and approachable.
Karst|Bastok|Bastokan president.|Firm political authority.
Gumbah|Bastok|Galka Talekeeper.|Youthful appearance; avoid equating appearance with wisdom.
Raogrimm|Bastok|Former Galka Talekeeper.|Reflective; contrast with Shadow Lord.
Zeid|Bastok|Galka dark knight.|Reserved, weary, quietly intimidating.
Shantotto|Windurst|Retired Orastery leader and powerful black mage.|Precise diction, self-assurance; test rhyming lines.
Ajido-Marujido|Windurst|Windurst Orastery minister.|Impatient intellectual energy.
Apururu|Windurst|Windurst Manustery minister.|Gentle, concerned but capable.
Star Sibyl|Windurst|Windurst's spiritual leader.|Serene and deliberate.
Semih Lafihna|Windurst|Sibyl Guard leader.|Watchful, disciplined command.
Nanaa Mihgo|Windurst|Mithran thief.|Playful confidence; avoid exaggerated caricature.
Lion|Rise of the Zilart|Gilgamesh's adopted daughter and an adventuring ally.|Bright, determined and natural.
Aldo|Rise of the Zilart|Tenshodo leader.|Resourceful, streetwise confidence.
Gilgamesh|Rise of the Zilart|Norg pirate leader.|Warm, robust, slightly rough.
Kam'lanaut|Rise of the Zilart|Archduke of Jeuno.|Polished political authority.
Eald'narche|Rise of the Zilart|Kam'lanaut's brother and political adviser.|Youthful appearance; controlled and unsettling.
Shadow Lord|Nation missions|Beastman war leader responsible for the Crystal War.|Demonic weight; prioritize intelligibility over extreme pitch.
Prishe|Chains of Promathia|Tavnazian patrol leader.|Bold, lively and blunt; not automatically a child voice.
Ulmia|Chains of Promathia|Tavnazian singer and Prishe's friend.|Clear, lyrical and compassionate.
Tenzen|Chains of Promathia|Far Eastern samurai.|Respectful and deliberate.
Selh'teus|Chains of Promathia|Mysterious Zilart youth.|Quiet, otherworldly restraint.
Louverance|Chains of Promathia|Elvaan knight.|Courtly, guarded delivery; identity ambiguity needs care.
Despachiaire|Chains of Promathia|Tavnazian elder.|Older, cautious and thoughtful.
Cherukiki|Chains of Promathia|Chebukki triplet.|Mischievous and quick; keep words clear.
Kukki-Chebukki|Chains of Promathia|Chebukki triplet.|Playful; distinguish from siblings.
Makki-Chebukki|Chains of Promathia|Chebukki triplet.|Playful; distinguish from siblings.
Aphmau|Treasures of Aht Urhgan|Royal puppetmaster with two automaton companions.|Young, caring, increasingly resolute.
Nashmeira|Treasures of Aht Urhgan|Aht Urhgan empress.|Consider matching Aphmau; identities are not automatically linked.
Naja Salaheem|Treasures of Aht Urhgan|Mercenary-company president.|Forceful, brisk and intimidating.
Abquhbah|Treasures of Aht Urhgan|Naja's assistant.|Anxious, eager to please.
Luzaf|Treasures of Aht Urhgan|Ephramadian prince and corsair.|Low-key, haunted dignity.
Gessho|Treasures of Aht Urhgan|Yagudo mercenary and Far Eastern agent.|Courteous, disciplined and slightly unusual.
Raubahn|Treasures of Aht Urhgan|Leader of the Immortals.|Controlled, austere and threatening.
Razfahd|Treasures of Aht Urhgan|Imperial prince.|Authoritative, intense conviction.
Lilisette|Wings of the Goddess|Dancer of mixed Hume and Elvaan heritage.|Expressive and spirited; mixed heritage is not a mandatory pitch effect.
Iroha|Rhapsodies of Vana'diel|Reisen Shrine priestess from the future.|Respectful, earnest and emotionally grounded.
Arciela|Seekers of Adoulin|Princess of Adoulin.|Warm but determined.
Ingrid|Seekers of Adoulin|Exorcist involved in Ygnas's curse.|Stern, precise, commanding.
'''
source_overrides={n:OFFICIAL for n in ['Lion',"Kam'lanaut","Eald'narche",'Shadow Lord','Prishe','Aphmau','Shantotto','Lilisette']}
source_overrides.update({n:BASTOK for n in ['Volker','Ayame','Naji','Iron Eater','Cid']})
source_overrides.update({n:SANDY for n in ['Halver','Trion','Pieuje','Curilla','Rahal']})
source_overrides.update({n:WIND for n in ['Ajido-Marujido','Apururu','Star Sibyl','Semih Lafihna']})
source_overrides.update({n:NEAR for n in ['Tenzen','Naja Salaheem','Gessho','Luzaf']})
source_overrides.update(Ulmia='https://finalfantasy.fandom.com/wiki/Ulmia',Iroha='https://finalfantasy.fandom.com/wiki/Iroha',Arciela='https://ffxiclopedia.fandom.com/wiki/Arciela',Ingrid='https://forum.square-enix.com/ffxi/archive/index.php/t-42089.html')
# Explicit lore corrections are reference suggestions, never silently applied to existing NPCs.
special={'Lion':('Hume','feminine',[]),'Prishe':('Elvaan','feminine',['elvaan']),'Ulmia':('Elvaan','feminine',['elvaan']),'Tenzen':('Hume','masculine',[]),"Selh'teus":('Zilart','masculine',[]),"Kam'lanaut":('Zilart','masculine',[]),"Eald'narche":('Zilart','masculine',[]),'Aphmau':('Hume','feminine',[]),'Nashmeira':('Hume','feminine',[]),'Shadow Lord':('Transformed Galka','masculine',['galka']),'Lilisette':('Hume / Elvaan','feminine',['elvaan']),'Iroha':('Hume','feminine',[]),'Arciela':('Hume','feminine',[]),'Gessho':('Yagudo','masculine',[]),'Luzaf':('Elvaan','masculine',['elvaan'])}
entries={}
for line in ROWS.strip().splitlines():
 name,story,description,direction=line.split('|');key=name.casefold();association=ASSOC.get(key,{})
 profile=association.get('profile') or {};race=profile.get('race','Unknown').title();preference=profile.get('preference','unknown');presets=profile.get('presets',[])
 race,preference,presets=special.get(name,(race,preference,presets))
 entries[key]=dict(name=name,story=story,race=race,gender={'masculine':'Masculine','feminine':'Feminine','unknown':'Unconfirmed'}[preference],preference=preference,presets=presets,description=description,direction=direction,aliases=[],sources=[source_overrides.get(name,COMP),'https://ffxiclopedia.fandom.com/wiki/'+quote(name.replace(' ','_'))],metadata_source='Existing reviewed NPC associations; special-model/lore suggestions require casting review.',zones=sorted({e['zone'] for e in association.get('entities',[])}),samples=[])
for a,b in [('Aphmau','Nashmeira'),('Raogrimm','Shadow Lord')]:
 entries[a.casefold()]['aliases']=[b];entries[b.casefold()]['aliases']=[a]
 entries[a.casefold()]['identity_note']='Related identity: '+b+'. Separate spoken names remain separate assignments.'
 entries[b.casefold()]['identity_note']='Related identity: '+a+'. Separate spoken names remain separate assignments.'
def sample(name,text,source,kind='Speaker-labelled wiki transcript excerpt'):
 entries[name.casefold()]['samples'].append(dict(text=text,source=source,kind=kind))
sample('Halver',"What do you want? Do you have something else to report? You are within the walls of Chateau d'Oraguille, home of royalty. Conduct yourself accordingly.",'User-supplied Halver recording transcript','User-verified game dialogue')
sample('Halver','I believe it will take some time for us to reach a decision. Your time will come in due course, my friend. Until then, be well.','User-supplied game chat log','User-verified game dialogue')
sample('Zeid',"Its layout and features resemble Zi'Tah, of that there can be no doubt. Yet the magic and warmth are gone, like we are in a different world entirely.",'User-supplied Zeid audition dialogue','User-verified game dialogue')
sample('Apururu',"He's right here. Please come with me!",WIND)
sample('Ajido-Marujido',"Great galloping gigas, I just can't get away from you...",WIND)
sample('Star Sibyl',"Don't come any closer...!",WIND)
sample('Pieuje',"Yes. I have an idea.",SANDY)
sample('Curilla',"A letter, Your Highness?",SANDY)
sample('Rahal',"I suggest Travialce. He is well versed in the geography of the region.",SANDY)
sample('Trion',"There are people we must defend, and an enemy we must defeat.","https://ffxiclopedia.fandom.com/wiki/The_Ruins_of_Fei%27Yin/Plot_Details")
(ROOT/'data/npc_reference.json').write_text(json.dumps(dict(schema=1,notes='Starter casting reference, not an exhaustive cutscene index. Contains spoilers. Directions are editorial suggestions; names/aliases are not auto-merged. Samples are user-provided or short attributed transcript excerpts, not DAT extraction.',npcs=entries),indent=2)+'\n',encoding='utf-8')
print(len(entries),'curated characters;',sum(len(r['samples']) for r in entries.values()),'dialogue samples')
