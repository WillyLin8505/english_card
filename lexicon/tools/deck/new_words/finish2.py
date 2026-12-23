"""#1693 1501-2000: meaning fixes and the concrete flag (Claude, 12/23) -> words_1501_2000.json"""
import json
W = json.load(open('words_raw2.json', encoding='utf-8'))
MEAN = {'génie': 'genius; engineering', 'passion': 'passion', 'talent': 'talent', 'plante': 'plant', 'grève': 'strike (work stoppage)',
        'gentil': 'kind, nice', 'avouer': 'to admit, to confess', 'vérifier': 'to check, to verify', 'doux': 'soft, gentle; sweet',
        'bourse': 'scholarship, grant; stock exchange', 'enceinte': 'pregnant; enclosure', 'vif': 'lively, bright, sharp',
        'normalement': 'normally', 'récit': 'story, account', 'marque': 'brand; mark', 'trait': 'line, stroke; feature',
        'calcul': 'calculation', 'billet': 'ticket; banknote', 'tentative': 'attempt', 'tort': 'wrong, fault', 'procureur': 'prosecutor',
        'libération': 'liberation, release', 'mairie': 'town hall', 'voile': 'sail; veil', 'franc': 'frank, honest; franc',
        'actualité': 'current events, news', 'égard': 'regard, consideration', 'démarche': 'step, procedure; gait',
        'immobilier': 'real estate', 'moral': 'morale, spirits', 'rang': 'rank; row', 'réflexion': 'thought, reflection',
        'présentation': 'presentation; introduction', 'réalisation': 'achievement; production', 'essai': 'attempt, try; essay',
        'remise': 'discount; handing over', 'batterie': 'battery; drums', 'essence': 'petrol, gasoline; essence', 'aise': 'ease, comfort',
        'caisse': 'checkout, till; box', 'génial': 'brilliant, great', 'pêche': 'fishing; peach', 'plateau': 'tray; plateau; set',
        'tas': 'pile, heap', 'voisin': 'neighbour', 'rentrée': 'back to school; return', 'feuille': 'leaf; sheet', 'délai': 'deadline, time limit',
        'majeur': 'major; of age', 'gamme': 'range; scale', 'fuite': 'leak; escape', 'standard': 'standard; switchboard',
        'invité': 'guest', 'dessin': 'drawing', 'conception': 'design, conception', 'ennemi': 'enemy', 'légende': 'legend; caption',
        'bac': 'baccalaureate (exam); ferry, tub', 'recourir': 'to resort to', 'veille': 'the day before, eve', 'gratuit': 'free (of charge)',
        'race': 'race; breed', 'dirigeant': 'leader, manager', 'stage': 'internship; course', 'venue': 'arrival, coming',
        'mail': 'email', 'tonne': 'tonne, ton', 'courses': 'shopping, errands', 'lunettes': 'glasses', 'archives': 'archives',
        'perso': 'personal (informal)', 'pote': 'buddy, mate', 'pub': 'ad, advert', 'charge': 'load; charge; responsibility',
        'établir': 'to establish, to set up', 'commander': 'to order', 'reconnaître': 'to recognize', 'tranquille': 'calm, quiet',
        'épreuve': 'test, ordeal', 'conduite': 'driving; behaviour', 'discuter': 'to discuss, to talk', 'coucher': 'to put to bed; to lay down',
        'monnaie': 'change (coins); currency', 'enlever': 'to remove, to take off', 'choc': 'shock, impact', 'disque': 'disc, record',
        'quasi': 'almost', 'normalement': 'normally', 'mont': 'mount, mountain', 'officier': 'officer', 'déjeuner': 'lunch; to have lunch',
        'go': '', 'appui': 'support', 'récupérer': 'to get back, to recover', 'mener': 'to lead', 'interne': 'internal; intern',
        'salarié': 'employee; salaried', 'tournée': 'tour; round (of drinks)', 'trou': 'hole', 'lever': 'to raise, to lift',
        'excuse': 'excuse; apology', 'libération': 'liberation, release', 'manuel': 'manual; textbook', 'attente': 'wait, waiting',
        'grève': 'strike (work stoppage)', 'cible': 'target', 'bête': 'animal, beast; stupid', 'vierge': 'virgin; blank',
        'guide': 'guide', 'immeuble': 'building, block of flats', 'souci': 'worry, concern', 'vigueur': 'vigour; in force',
        'calcul': 'calculation', 'moral': 'morale, spirits', 'quart': 'quarter', 'idéal': 'ideal', 'aura': '',
        'débat': 'debate', 'trafic': 'traffic; trafficking', 'angle': 'angle; corner', 'enfer': 'hell', 'pardon': 'sorry, excuse me; forgiveness',
        'relever': 'to raise, to lift up; to notice', 'tome': 'volume (book)', 'do': '', 'foot': 'football, soccer', 'luxe': 'luxury',
        'manifestation': 'protest, demonstration; event', 'pré': 'meadow', 'reposer': 'to rest; to put back', 'vague': 'wave; vague',
        'convenir': 'to suit; to agree', 'degré': 'degree', 'mine': 'mine; look, appearance', 'miner': 'to undermine; to mine',
        'repos': 'rest', 'sec': 'dry', 'trésor': 'treasure', 'évidence': 'obviousness, evidence', 'bourse': 'scholarship, grant; stock exchange',
        'mail': 'email', 'tonne': 'tonne, ton', 'tir': 'shot, shooting', 'parisien': 'Parisian', 'collectif': 'collective',
        'organisme': 'body, organization; organism', 'fixer': 'to fix, to set; to stare at', 'user': 'to wear out', 'baiser': 'kiss',
        'fouler': 'to tread; to sprain', 'gay': 'gay', 'rock': 'rock (music)', 'olivier': '', 'bain': 'bath', 'dent': 'tooth', 'alimentation': 'food, diet; supply'}
CONCRETE = set('''forêt orange usine aventure dessin huile robe étoile métro rivière doigt fruit magasin arbre papa vélo neige pluie
bain dent plante couverture empereur trou cacher casser princesse fenêtre frapper étage chaussure jambe viande poisson chocolat
automne immeuble ordinateur os outil pêche poche feuille sucre bière drapeau douche doucher lunettes oiseau oreille lèvre queue
fleur danse livre microscope vallée mont montagne trésor pousser jeter lever sommeil debout drogue incendie vague pluie caisse
cercle ombre pré tas bloc foule batterie disque guide robe bac pause échec bébé épouser baiser studio atelier boucher
monnaie billet portable magazine portrait cible tournoi photo inviter invité dormir déjeuner sec chaleur lourd léger plat
cuisine pomme bateau cheval chien chat orange voisin copain pote foot gardien juge colonel commandant lieutenant'''.split())
out = []
for x in W:
    m = MEAN.get(x['lemma']) or x['meaning_en'].split(' (')[0]
    out.append({'lemma': x['lemma'], 'pos': x['pos'], 'rank': x['rank'], 'meaning_en': m, 'concrete': x['lemma'] in CONCRETE,
                'guid': x['guid'], 'cefr': x['cefr'], 'source_position': x['list_position']})
json.dump(out, open('words_1501_2000.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), 'concrete', sum(o['concrete'] for o in out))
