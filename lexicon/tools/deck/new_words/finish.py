"""#1693: meaning fixes and the concrete flag (Claude, 12/22) -> words_1001_1500.json"""
import json
W = json.load(open('words_raw.json', encoding='utf-8'))
MEAN = {'tableau': 'painting; board, table', 'uniquement': 'only, solely', 'madame': 'Mrs, madam', 'peau': 'skin',
        'arrêt': 'stop; stopping', 'bonheur': 'happiness', 'budget': 'budget', 'dedans': 'inside', 'populaire': 'popular',
        'retrait': 'withdrawal', 'boucher': 'to block, to plug', 'capacité': 'capacity, ability', 'dessous': 'underneath',
        'gueule': 'mouth (of an animal); mug, face (slang)', 'réaliser': 'to carry out, to achieve; to realize', 'désolé': 'sorry',
        'noël': 'Christmas', 'papier': 'paper', 'nul': 'no, not any; useless', 'unité': 'unit; unity', 'chiffre': 'figure, digit',
        'coin': 'corner', 'largement': 'widely, largely', 'voire': 'even, indeed', 'champ': 'field', 'foi': 'faith',
        'lycée': 'high school', 'québécois': 'Quebecois, from Quebec', 'verre': 'glass', 'assurance': 'insurance; confidence',
        'masse': 'mass', 'pensée': 'thought', 'quitter': 'to leave', 'vert': 'green', 'commune': 'town, municipality',
        'dommage': 'damage; pity, shame', 'entretien': 'interview; upkeep', 'revue': 'magazine, review', 'roman': 'novel',
        'tiers': 'third', 'conséquence': 'consequence', 'claude': '', 'collège': 'middle school', 'ouvrage': 'work (book, piece of work)',
        'souvenir': 'memory; souvenir', 'test': 'test', 'disposition': 'arrangement; disposal', 'nommer': 'to name, to appoint',
        'indiquer': 'to indicate, to show', 'inscrire': 'to register, to enrol; to write down', 'prise': 'taking, hold; plug socket',
        'revanche': 'revenge; return match', 'bordel': 'mess (slang); brothel', 'foutre': 'to do, to put (vulgar)', 'pointer': 'to point',
        'secours': 'help, rescue', 'blague': 'joke', 'crime': 'crime', 'fiche': 'form, card, sheet', 'garer': 'to park',
        'chômage': 'unemployment', 'distribution': 'distribution', 'net': 'clear, sharp; net', 'reprise': 'resumption; revival',
        'tenue': 'outfit, clothes; behaviour', 'amoureux': 'in love', 'bateau': 'boat, ship', 'bilan': 'assessment, results',
        'cabinet': 'office, practice; cabinet', 'cap': 'cape (headland); course', 'précis': 'precise, accurate', 'office': 'office, function',
        'retourner': 'to return, to go back; to turn over', 'barre': 'bar, rod', 'mérite': 'merit', 'influencer': 'to influence',
        'figurer': 'to appear, to feature', 'issu': 'coming from, born of', 'humain': 'human', 'statistique': 'statistic',
        'logique': 'logic', 'sexe': 'sex', 'piste': 'track, trail; runway', 'défaut': 'flaw, defect', 'demeurer': 'to remain; to live',
        'exposition': 'exhibition', 'patron': 'boss', 'rencontre': 'meeting, encounter', 'mandat': 'mandate, term of office',
        'humanité': 'humanity', 'test': 'test', 'quotidien': 'daily, everyday', 'appareil': 'device, appliance', 'dit': '',
        'cent': 'hundred', 'mille': 'thousand', 'milliard': 'billion', 'auto': 'car', 'chute': 'fall', 'glace': 'ice; ice cream; mirror',
        'gare': 'train station', 'goût': 'taste', 'côte': 'coast; rib', 'atteindre': 'to reach, to attain', 'contrairement': 'unlike, contrary to',
        'communication': 'communication', 'consommation': 'consumption', 'caractère': 'character, nature', 'enseignement': 'teaching, education',
        'lendemain': 'the next day', 'musée': 'museum', 'conseiller': 'adviser', 'génération': 'generation', 'examen': 'exam',
        'courage': 'courage', 'café': 'coffee; café', 'chat': 'cat', 'lancer': 'to throw; to launch', 'tirer': 'to pull; to shoot',
        'personnage': 'character (in a story)', 'situer': 'to locate, to place', 'autorité': 'authority', 'certainement': 'certainly',
        'pensée': 'thought', 'propriétaire': 'owner', 'propriété': 'property', 'détail': 'detail', 'distance': 'distance',
        'lecture': 'reading', 'maman': 'mum, mom', 'docteur': 'doctor', 'crédit': 'credit; loan', 'reine': 'queen', 'boîte': 'box',
        'monter': 'to go up, to climb', 'sentiment': 'feeling', 'kilomètre': 'kilometre', 'aéroport': 'airport', 'informatique': 'computing, IT',
        'volume': 'volume', 'division': 'division', 'médecine': 'medicine', 'considérer': 'to consider', 'faim': 'hunger',
        'espagnol': 'Spanish', 'lune': 'moon', 'bateau': 'boat', 'chuter': 'to fall, to drop', 'croix': 'cross', 'pratique': 'practical',
        'complet': 'full; complete', 'numérique': 'digital', 'sommet': 'summit, top', 'scolaire': 'school (adj.), academic',
        'métier': 'job, trade', 'patrimoine': 'heritage', 'marc': '', 'canal': 'canal; channel', 'comte': 'count, earl',
        'estimer': 'to estimate; to esteem', 'élu': 'elected; elected official', 'précédent': 'previous', 'arabe': 'Arabic, Arab',
        'juif': 'Jewish', 'musulman': 'Muslim', 'policier': 'police (adj.); detective (story)', 'nourriture': 'food',
        'balle': 'ball; bullet', 'climat': 'climate', 'conflit': 'conflict', 'restaurer': 'to restore', 'seine': ''}
# picturable for the hamster animation: concrete objects, places, animals, body parts, visible actions / states
CONCRETE = set('''tableau bébé côte peau sac siège vent bouche boucher chaud gueule rire salut sœur vin capitaine front papier
tribunal télé accident festival journaliste anniversaire café chat coin lancer pont tirer bleu cuisine cuisiner football planète verre
artiste maman mur soldat triste vert vider célébrer château machine rose salon écran acteur bruit docteur reine boîte cheval danse
danser monter palais moteur cerveau sourire tourner alcool arme battre fleur jardin lac auto chasser concert dormir jaune joli nez
cadeau conduire bar champion chute chuter croix garçon pain repas vêtement échelle aéroport gare glace plage garer clé montagne
nourriture lait lune bateau appartement faim douleur restaurant balle barre bibliothèque peinture printemps vendre choisir entrer
musée prince secrétaire mari avocat bâtiment patron sale magnifique énorme lycée collège bizarre ajouter rentrer approcher
cent mille vingt danger quitter construire baisser revoir pointer dépenser terminer
colère joie agriculture kilomètre station piste canal sommet star héros employé'''.split())
out = []
for x in W:
    m = MEAN.get(x['lemma']) or x['meaning_en'].split(' (')[0]
    out.append({'lemma': x['lemma'], 'pos': x['pos'], 'rank': x['rank'], 'meaning_en': m, 'concrete': x['lemma'] in CONCRETE,
                'guid': x['guid'], 'cefr': x['cefr'], 'source_position': x['list_position']})
json.dump(out, open('words_1001_1500.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), 'concrete', sum(o['concrete'] for o in out))
