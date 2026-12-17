"""写出节气插画的生成清单 scripts/illust-jobs.json，交给 gen_illust.py 跑。

每个节气两类图：
  {slug}-hero  竖幅主图（832×1216），画这个节气的整体景致，上半部留天空
  {slug}-p1..3 三候小图（896×672），各画一候
用 Krea-2 Turbo：主图是清代宫廷风俗画式的绢本设色，画进这个节气的习俗与人物；
三候小图是花鸟草虫册页。颜色用节气色的英文描述引导。
"""
import json
from pathlib import Path

# slug, 节气色的英文描述, 主图景致, (三候各一句)
TERMS = [
    ('lichun', 'soft pine-pollen yellow-green (#C2D98A) with celadon and warm cream',
     'Beginning of Spring in a riverside village: the river ice is breaking into floating plates, a fisherman pushes a small boat through the thaw, on the bank villagers in padded robes lead a decorated clay spring ox in a procession, children carry willow sprigs, thatched houses and a stone bridge, old willows with tiny yellow-green buds, distant mountains fading into mist',
     ('the east wind thawing a frozen river, cracked ice plates drifting apart, wind lines over the water',
      'small insects stirring awake in thawing soil among roots and early sprouts, close view of the ground',
      'fish swimming up to the thin ice under the river surface, seen from the bank, ice plates floating above them')),
    ('yushui', 'pale water green (#CFE8DC) with misty grey-blue and cream',
     'Rain Water: fine spring drizzle over a riverside village, a young couple carrying gift baskets and an umbrella cross an arched bridge to visit her parents, an otter on a rock beside a row of fish, wild geese flying north under low clouds, fresh grass sprouting along the wet banks',
     ('an otter on a river rock laying caught fish in a neat row beside it, light rain',
      'a skein of wild geese flying north over misty hills',
      'tender green shoots and grass sprouting from moist earth after rain, close view')),
    ('jingzhe', 'peach-blossom pink (#F0888F) with fresh green and cream',
     'Awakening of Insects: a hillside orchard of peach trees in full pink blossom, farmers burning bundles of herbs in the fields so smoke drives away insects, children eating pears under the trees, an oriole on a branch, dark spring thunderclouds gathering behind the mountains',
     ('a peach branch just bursting into pink blossom, close view',
      'a yellow oriole singing on a blossoming branch',
      'a hawk fading into mist while a turtledove appears on a branch, spring mountains behind')),
    ('chunfen', 'willow green (#9DBF5A) with soft sky blue and cream',
     'Spring Equinox: a willow-lined riverbank, children and adults flying many kites shaped like swallows and butterflies, swallows darting over the water, farmers ploughing green fields with water buffalo, faint lightning in far clouds',
     ('pairs of swallows returning, flying low under a willow tree',
      'dark spring thunderclouds rolling low over green fields, a few farmers in straw capes hurrying along a path',
      'a thin lightning bolt in distant purple-grey clouds above a willow lake')),
    ('qingming', 'sky celadon blue-green (#A9CFCB) with pale violet and cream',
     'Clear and Bright: misty green hills after light rain, families in spring robes walk along a mountain path to sweep ancestral tombs, others on a spring outing with a picnic, paulownia trees blooming pale violet, a faint rainbow over terraced fields',
     ('a paulownia branch with clusters of pale violet trumpet flowers',
      'a field mouse hiding in grass while a small quail stands in the open meadow',
      'a faint rainbow over misty green terraced hills')),
    ('guyu', 'bean green (#7FA36B) with tea green and cream',
     'Grain Rain: tea terraces on rolling hills, women in straw hats picking tea leaves into baskets, below them a garden of blooming pink and white peonies where scholars stroll, a hoopoe on a mulberry branch, a pond with duckweed',
     ('a still pond with fresh duckweed spreading on the water surface',
      'a turtledove preening its feathers on a branch',
      'a hoopoe with its crest raised landing on a mulberry branch with young leaves')),
    ('lixia', 'jade teal green (#4DB7A0) with deep green and cream',
     'Beginning of Summer: a lush village with green rice paddies, under a big tree villagers weigh a laughing child on a large hanging steelyard, children with egg pouches knotted on strings, frogs among reeds, trees in full leaf',
     ('a green frog singing among reeds at the edge of a paddy field',
      'two or three pink earthworms emerging from moist dark soil after rain, among fallen leaves and young plants',
      'snake gourd vines climbing a bamboo trellis with small white fringed flowers')),
    ('xiaoman', 'pale straw yellow (#E9C75A) with soft green and cream',
     'Grain Buds: a farmstead with mulberry trees where women feed silkworms on bamboo trays, a wooden waterwheel turning in a stream to irrigate the fields, wheat fields filling but still green-gold, early summer breeze',
     ('wild sowthistle plants flowering with small yellow blossoms in a field edge',
      'delicate thin grasses withering and drying under strong sunlight',
      'ears of wheat ripening from green to gold, close view')),
    ('mangzhong', 'apricot orange-yellow (#F5A742) with golden wheat and cream',
     'Grain in Ear: farmers harvest golden wheat with sickles while others transplant rice seedlings in flooded paddies, girls tie colourful silk ribbons onto flowering trees to see off the flower goddess, green plums on a branch in the foreground',
     ('tiny newborn mantises hatching from an egg case on a twig',
      'a shrike singing on a thorny branch',
      'a quiet blackbird sitting silently in dense summer foliage')),
    ('xiazhi', 'pomegranate red (#C93A40) with deep green and cream',
     'Summer Solstice: a courtyard with a pomegranate tree covered in vivid red flowers under the high midsummer sun, people resting in the shade of a pavilion with round fans eating bowls of noodles, tiled roofs, cicadas on the trunk',
     ('a deer shedding its antlers in a summer forest',
      'a cicada singing on a tree trunk',
      'pinellia plants with hooded green spathes growing in shady grass')),
    ('xiaoshu', 'pale lotus-root mauve pink (#DDB8C6) with lotus green and cream',
     'Lesser Heat: a wide lotus pond with small boats gliding among pale pink lotus, in a courtyard by the pond villagers air books, scrolls and clothes on racks in the strong sunlight, willows swaying in warm wind',
     ('warm wind blowing across rippling grass and lotus leaves',
      'a cricket resting on an old earthen wall in shade',
      'a young eagle practising flight and hunting over open fields')),
    ('dashu', 'cinnabar vermilion (#D9492B) with dusk violet and cream',
     'Greater Heat: summer dusk on a river, villagers launch a decorated paper boat to send away the heat, fireflies glow over tall grass, towering storm clouds lit orange-red',
     ('fireflies rising and glowing above damp grass at night',
      'steamy humid earth with mist rising over a wet field and lush plants',
      'a sudden heavy summer downpour: dense slanting rain streaks over a lotus pond, willows bending, rings of ripples on the water')),
    ('liqiu', 'autumn olive-gold (#C8B14A) with soft green and cream',
     'Beginning of Autumn: a terraced mountain village where red chillies, yellow corn and pumpkins are spread to dry on the rooftops, a family eating watermelon under a tree, the first cool wind bending the grass',
     ('a cool breeze bending tall grass and leaves',
      'morning mist and dew settling over meadows at dawn',
      'a cicada clinging to a branch with a few yellowing leaves')),
    ('chushu', 'withered tan (#D3B17D) with golden rice and cream',
     'End of Heat: a river at twilight with hundreds of lotus lanterns floating downstream, fishing boats with sails setting out to sea, harvested rice sheaves stacked on the banks, an eagle circling',
     ('an eagle on a rock with caught birds laid out before it',
      'a bleak, quiet autumn landscape with sparse trees and pale sky',
      'bundled sheaves of ripe grain standing in a harvested field')),
    ('bailu', 'moon-white pale blue (#D6ECF0) with silver grey and cream',
     'White Dew: dawn by a reed marsh, villagers in robes gather dew from grass and leaves into bowls, white dew beads on reeds, wild geese arriving, a pale moon fading in the sky',
     ('a skein of wild geese arriving over a reed marsh',
      'swallows flying south away from a riverside village',
      'small birds gathering seeds and berries to store for winter')),
    ('qiufen', 'amber orange-brown (#CA6924) with gold and cream',
     'Autumn Equinox: a moonlit courtyard with an altar of mooncakes, fruit and incense set out to worship the moon, a family gathered, osmanthus trees in golden bloom, amber autumn hills beyond the wall',
     ('the last thunderclouds breaking up and fading in a calm autumn sky',
      'insects sealing the entrances of their burrows with earth, close view of the ground',
      'a river receding, revealing pebbles and dry banks')),
    ('hanlu', 'dark indigo slate blue (#425066) with yellow chrysanthemum accents and cream',
     'Cold Dew: friends climb a mountain path to a pavilion on the peak, yellow chrysanthemums bloom along the rocks, a cold lake below at dusk with wild geese flying in a V formation',
     ('wild geese landing on a cold lake at dusk',
      'sparrows flying over the sea while clams lie on the wet shore',
      'yellow chrysanthemums blooming beside a stone')),
    ('shuangjiang', 'russet tea-brown red (#B35C44) with frost white and cream',
     "Frost's Descent: mountains covered in red and russet maple foliage, travellers on a path admiring the leaves, persimmon trees laden with orange fruit beside a farmhouse, white frost on the grass",
     ('a dhole in an autumn forest with its prey laid out before it',
      'yellow leaves falling from trees onto a path',
      'beetles and crickets tucked asleep in a hollow beneath fallen russet leaves at the foot of an old tree, cross-section of the ground')),
    ('lidong', 'grey-green slate (#75878A) with pale ice white and cream',
     'Beginning of Winter: a village courtyard with steam rising from dumpling baskets, a pond with the first thin ice, bare trees, a pheasant at the water edge, low grey sky over pale hills',
     ('a still pond starting to freeze at its edges with thin ice',
      'frost-hardened frozen ground with bare stalks and frost crystals',
      'a pheasant by the sea shore with large clam shells on the sand')),
    ('xiaoxue', 'soft off-white (#F3F9F1) with pale grey-green and cream',
     'Lesser Snow: first light snow on a quiet village, families hang cured meat and dried fish under the eaves, two men pound glutinous rice in a stone mortar, thin snow on roofs and bare branches',
     ('a grey winter sky over empty hills, no rainbow, quiet and still',
      'thin mist rising from the ground while cold air settles over a valley',
      'a closed wooden gate in a snowy courtyard wall, winter sealed in')),
    ('daxue', 'old-silver grey-green (#BACAC6) with snow white and cream',
     'Greater Snow: heavy snow over mountains and pine forests, children skate and pull sledges on a frozen river, a small pavilion with a scholar warming his hands, snow-laden branches',
     ('a small bird huddled silently on a snowy branch',
      'two tigers walking together in a snowy forest',
      'slender iris-like green leaves sprouting through the snow')),
    ('dongzhi', 'deep xuan black-maroon (#3B2A2A) night palette with moonlight silver',
     'Winter Solstice: the longest night, a snowy village under a full moon, warm lamplight in an ancestral hall where a family makes offerings, a child by the window paints a plum-blossom chart for counting the nines of winter',
     ('a cross-section of cold winter soil under a thin layer of snow, two small pink earthworms curled into loose knots in a burrow, grass roots above',
      'an elk standing in snow after shedding its antlers',
      'spring water bubbling up beneath ice in a frozen stream')),
    ('xiaohan', 'rouge crimson (#9D2933) plum blossoms against snow white and cream',
     'Lesser Cold: a scholar on a donkey with his servant crosses a snowy bridge to seek plum blossoms, red plum trees blooming on dark branches, a magpie carrying a twig to its nest',
     ('wild geese turning north across a winter sky',
      'a magpie building a nest of twigs in a bare tree',
      'a pheasant calling in a snowy field')),
    ('dahan', 'crow-blue dark grey (#424C50) with ice white and cream',
     'Greater Cold: a lake frozen solid, villagers sweep dust and clean their houses to prepare for the new year, red paper lanterns, a rooster in the snowy farmyard, a falcon flying over the ice',
     ('a hen sitting on eggs in a straw nest in a farmyard shed',
      'a falcon diving swiftly through cold winter air',
      'a wide lake frozen thick and solid, cracked white ice dusted with snow, withered reeds standing in the ice along the shore')),
]


# 第一轮不合用、改了描述重画的几张：换种子
RESEED = {'chunfen-p2': 901, 'dashu-p3': 902, 'dongzhi-p1': 903, 'dahan-p3': 904, 'lixia-p2': 905, 'shuangjiang-p3': 906}


def build() -> list[dict]:
    jobs = []
    for i, (slug, color, scene, pentads) in enumerate(TERMS):
        jobs.append({
            'id': f'{slug}-hero', 'w': 832, 'h': 1216, 'seed': 100 + i,
            'engine': 'krea2', 'raw': True,
            'prompt': 'An album leaf painting in the manner of a Qing dynasty court genre painting, ink and mineral colours on aged silk. '
                      f'{scene}. Fine detailed brushwork with outlines, many small figures, layered depth, '
                      f'soft faded palette led by {color}, with malachite green, ochre and indigo, '
                      'silk texture with gentle age stains and slight craquelure, museum scan quality, no inscription, no seals.',
        })
        for k, p in enumerate(pentads, 1):
            jobs.append({
                'id': f'{slug}-p{k}', 'w': 896, 'h': 672, 'seed': RESEED.get(f'{slug}-p{k}', 200 + i * 3 + k),
                'engine': 'krea2', 'raw': True,
                'prompt': 'A horizontal album leaf painting in the manner of a Qing dynasty court bird-and-flower painter, ink and colours on aged silk. '
                          f'It shows {p}. Meticulous gongbi brushwork, one focused subject with natural empty silk around it, the painting fills the whole image edge to edge with no mounting border, '
                          f'soft faded palette led by {color}, '
                          'silk texture with gentle age stains, museum scan quality, no inscription, no seals.',
            })
    return jobs


if __name__ == '__main__':
    out = Path(__file__).with_name('illust-jobs.json')
    out.write_text(json.dumps(build(), ensure_ascii=False, indent=1), encoding='utf-8')
    print(out, len(build()))
