import time
import random
from os.path import commonprefix
from pathlib import Path
from path import *
from utils import load_json, save_json, get_describe_name, download_img
from AmbrApi.models import Character, Weapon, ELEMENT_MAP, Monster
from AmbrApi.data_source import ambr_requests, github_requests, download_from_ambr
from AmbrApi.api import *

from draw_character_map import draw_character_map
from draw_monster_map import draw_monster_map
from draw_material_map import draw_material_map, material_map_file_name

ARTIFACT_PART_MAP = {
    'EQUIP_BRACER':   '生之花',
    'EQUIP_NECKLACE': '死之羽',
    'EQUIP_SHOES':    '时之沙',
    'EQUIP_RING':     '空之杯',
    'EQUIP_DRESS':    '理之冠'
}

# 角色从 1 级升到 90 级的经验与摩拉消耗（所有角色相同）
CHARACTER_LEVELUP_MORA_TO_90 = 1_672_530
CHARACTER_LEVELUP_HERO_WIT = 419


def update_constant():
    """更新基础数据"""
    if avatar_list := ambr_requests(AVATAR_LIST_API):
        save_json(avatar_list['items'], RAW / 'avatar_list.json')
        print('>>>角色列表raw更新完成')
    else:
        print('>>>角色列表raw更新失败')
    time.sleep(2)

    # if avatar_detail := github_requests():
    #     save_json(avatar_detail, RAW / 'Avatar.json')
    #     print('>>>角色信息raw更新完成')
    # else:
    #     print('>>>角色信息raw更新失败')
    # time.sleep(1)

    if material_list := ambr_requests(MATERIAL_LIST_API):
        save_json(material_list, RAW / 'materials.json')
        print('>>>材料列表raw更新完成')
    else:
        print('>>>材料列表raw更新失败')
    time.sleep(2)

    if weapon_list := ambr_requests(WEAPON_LIST_API):
        save_json(weapon_list['items'], RAW / 'weapon_list.json')
        print('>>>武器列表raw更新完成')
    else:
        print('>>>武器列表raw更新失败')
    time.sleep(2)

    if artifact_suit_list := ambr_requests(ARTIFACT_LIST_API):
        save_json(artifact_suit_list['items'], RAW / 'artifact_suit_list.json')
        print('>>>圣遗物套装列表raw更新完成')
    else:
        print('>>>圣遗物套装列表raw更新失败')
    time.sleep(2)

    if monster_list := ambr_requests(MONSTER_LIST_API):
        save_json(monster_list['items'], RAW / 'monster_list.json')
        print('>>>原魔列表raw更新完成')
    else:
        print('>>>原魔列表raw更新失败')
    time.sleep(2)

    # # 更新角色曲线
    # if data := ambr_requests(AVATAR_CURVE_API):
    #     save_json(data, RAW / 'avatar_curve.json')
    #     print('>>>角色曲线raw更新完成')
    # else:
    #     print('>>>角色曲线raw更新失败')
    # time.sleep(2)
    # 更新武器曲线
    # if data := ambr_requests(WEAPON_CURVE_API):
    #     save_json(data, RAW / 'weapon_curve.json')
    #     print('>>>武器曲线raw更新完成')
    # else:
    #     print('>>>武器曲线raw更新失败')
    # time.sleep(2)
    # # 更新原魔曲线
    # if data := ambr_requests(MONSTER_CURVE_API):
    #     save_json(data, RAW / "monster_curve.json")
    #     print(">>>原魔曲线raw更新完成")
    # else:
    #     print(">>>原魔曲线raw更新失败")
    # time.sleep(2)
    # 更新属性map
    # if data := ambr_requests(属性Map_API):
    #     # 手动修正单手剑
    #     data.update({'WEAPON_SWORD_ONE_HAND': '单手剑'})
    #     save_json(data, DATA / '属性Map.json')
    #     print('>>>属性map更新完成')
    # else:
    #     print('>>>属性map更新失败')


def update_character():
    avatar_list = load_json(RAW / 'avatar_list.json')
    avatar_alias_file = load_json(DATA / '角色列表.json')
    type_file = load_json(DATA / '类型.json')
    weapon_type_data = load_json(DATA / '武器类型.json')
    prop_map = load_json(DATA / '属性Map.json')

    skip_ids = {'10000117', '10000118'}

    for avatar_id, avatar_data in avatar_list.items():
        if avatar_id in skip_ids:
            print(f'>>>>>>跳过角色[{avatar_data["name"]}](ID: {avatar_id})')
            continue
        # if avatar_id.startswith(('10000005', '10000007')):
        #     continue
        ambr_data_file_path = AVATAR_RAW / f'{avatar_id}.json'
        print(f'>>>>>>更新[{avatar_data["name"]}]信息')
        map_img_path = CHARACTER_MAP_RESULT / f'{avatar_data["name"]}.jpg'

        need_update = False
        # 更新角色别名数据
        if avatar_id not in avatar_alias_file:
            avatar_alias_file[avatar_id] = [avatar_data['name']]

        # 更新类型数据
        weapon_type = prop_map[avatar_data['weaponType']]
        if avatar_data['name'] not in weapon_type_data:
            weapon_type_data[avatar_data['name']] = weapon_type
        if weapon_type not in type_file['角色']['武器类型']:
            type_file['角色']['武器类型'][weapon_type] = []
        if avatar_data['name'] not in type_file['角色']['武器类型'][weapon_type]:
            type_file['角色']['武器类型'][weapon_type].append(avatar_data['name'])
        element_type = ELEMENT_MAP[avatar_data['element']]
        if element_type not in type_file['角色']['元素类型']:
            type_file['角色']['元素类型'][element_type] = []
        if avatar_data['name'] not in type_file['角色']['元素类型'][element_type]:
            type_file['角色']['元素类型'][element_type].append(avatar_data['name'])

        if not map_img_path.exists():
            need_update = True
        if not ambr_data_file_path.exists():
            save_json(ambr_requests(AVATAR_INFO_API.format(avatar_id)), ambr_data_file_path)
            need_update = True
        elif avatar_data.get('beta'):
            new_data = ambr_requests(AVATAR_INFO_API.format(avatar_id))
            old_data = load_json(ambr_data_file_path)
            if new_data != old_data:
                need_update = True
                save_json(new_data, ambr_data_file_path)

        if need_update:
            draw_character_map(Character.model_validate(load_json(ambr_data_file_path)))

    save_json(avatar_alias_file, DATA / '角色列表.json')
    save_json(weapon_type_data, DATA / '武器类型.json')
    save_json(type_file, DATA / '类型.json')

    avatar_detail_file = load_json(RAW / 'Avatar.json')
    region_data = load_json(DATA / '角色地区.json')
    for avatar_detail in avatar_detail_file:
        if avatar_id in skip_ids:
            print(f'>>>>>>跳过角色详情处理[{avatar_detail["Name"]}](ID: {avatar_id})')
            continue
        ambr_data = load_json(AVATAR_RAW / f"{avatar_detail['Id']}.json")
        save_file = DATA / 'avatar' / f"{avatar_detail['Id']}.json"
        if save_file.exists():
            avatar_info = load_json(save_file)
        else:
            avatar_info = {
                'id':            avatar_detail['Id'],
                'name':          avatar_detail['Name'],
                'element':       avatar_detail['FetterInfo']['VisionBefore'],
                'weapon':        weapon_type_data[avatar_detail['Name']],
                'rank':          5 if avatar_detail['Quality'] == 105 else avatar_detail['Quality'],
                'region':        region_data.get(avatar_detail['Name'], '未知'),
                'icon': {
                    'avatar': avatar_detail['Icon'],
                    'side': avatar_detail['SideIcon'],
                    'card': avatar_detail['Icon'] + '_Card',
                    'splash': avatar_detail['Icon'].replace('Icon', 'Img').replace('UI_', 'UI_Gacha_'),
                    'slice': avatar_detail['Icon'].replace('UI_', 'UI_Gacha_')
                },
                'property':      {},
                'talent':        {},
                'constellation': {}
            }
        if not (avatar_icon := RESOURCES / 'avatar' / f"{avatar_info['icon']['avatar']}.png").exists():
            download_from_ambr(avatar_icon)
        if not (avatar_side_icon := RESOURCES / 'avatar_side' / f"{avatar_info['icon']['side']}.png").exists():
            try:
                download_img(f"https://upload-bbs.mihoyo.com/game_record/genshin/character_side_icon/{avatar_info['icon']['side']}.png", avatar_side_icon)
            except Exception:
                try:
                    download_img(f"https://enka.network/ui/{avatar_info['icon']['side']}.png", avatar_side_icon)
                except Exception:
                    pass
        if not (avatar_splash_icon := RESOURCES / 'splash' / f"{avatar_info['icon']['splash']}.png").exists():
            download_from_ambr(avatar_splash_icon)
        avatar_info['property'] = [
            {
                'base':    ambr_data['upgrade']['prop'][0],
                'promote': [p['addProps']['FIGHT_PROP_BASE_HP']
                            for p in ambr_data['upgrade']['promote'][1:]
                            ]
            },
            {
                'base':    ambr_data['upgrade']['prop'][1],
                'promote': [p['addProps']['FIGHT_PROP_BASE_ATTACK']
                            for p in ambr_data['upgrade']['promote'][1:]
                            ]
            },
            {
                'base':    ambr_data['upgrade']['prop'][2],
                'promote': [p['addProps']['FIGHT_PROP_BASE_DEFENSE']
                            for p in ambr_data['upgrade']['promote'][1:]
                            ]
            },
            {
                'name': list(ambr_data['upgrade']['promote'][-1]['addProps'].keys())[-1],
                'promote': [
                    list(p['addProps'].values())[-1]
                    for p in ambr_data['upgrade']['promote'][1:]
                ]
            }
        ]

        for skill in avatar_detail['SkillDepot']['Skills']:
            avatar_info['talent'][str(skill['Id'])] = {
                'name': skill['Name'],
                'icon': skill['Icon']}
        avatar_info['talent'][str(avatar_detail['SkillDepot']['EnergySkill']['Id'])] = {
            'name': avatar_detail['SkillDepot']['EnergySkill']['Name'],
            'icon': avatar_detail['SkillDepot']['EnergySkill']['Icon']
        }
        for skill in avatar_detail['SkillDepot']['Inherents']:
            avatar_info['talent'][str(skill['Id'])] = {
                'name': skill['Name'],
                'icon': skill['Icon']}
        for c in avatar_detail['SkillDepot']['Talents']:
            avatar_info['constellation'][str(c['Id'])] = {
                'name': c['Name'],
                'icon': c['Icon']
            }
        c3_name = get_describe_name(avatar_detail['SkillDepot']['Talents'][2]['Description'])
        c5_name = get_describe_name(avatar_detail['SkillDepot']['Talents'][4]['Description'])
        avatar_info['talent_fix'] = {}
        if c3_name:
            for tid, t in avatar_info['talent'].items():
                if t['name'] == c3_name:
                    avatar_info['talent_fix'][tid] = t['name']
        if c5_name:
            for tid, t in avatar_info['talent'].items():
                if t['name'] == c5_name:
                    avatar_info['talent_fix'][tid] = t['name']
        if 'damage' not in avatar_info:
            avatar_info['damage'] = []
        if 'buff' not in avatar_info:
            avatar_info['buff'] = []
        save_json(avatar_info, save_file)


def update_material():
    """
    更新材料信息
    """
    avatar_list_data = load_json(RAW / 'avatar_list.json')
    skip_ids = {'10000117', '10000118'}
    material_dict: dict[str, dict] = {item['name']: {'id':     item['id'],
                                                     '名称':   item['name'],
                                                     '稀有度': item['rank'],
                                                     '图标':   item['icon'],
                                                     } for item in load_json(RAW / 'materials.json')['items'].values()}
    avatar_infos = [
        Character.model_validate_json((AVATAR_RAW / f'{avatar_id}.json').read_text(encoding='utf-8'))
        for avatar_id in avatar_list_data
        if avatar_id not in skip_ids
    ]
    avatar_materials: dict[str, list[int]] = {avatar.name: avatar.get_material_ids() for avatar in avatar_infos}
    for material in material_dict.values():
        if (MATERIAL_RAW / f'{material["id"]}.json').exists():
            material_info = load_json(MATERIAL_RAW / f'{material["id"]}.json')
        else:
            print(f'>>>>>>获取 {material["id"]} 材料信息')
            material_info = ambr_requests(MATERIAL_INFO_API.format(material['id'])) or {}
            save_json(material_info, MATERIAL_RAW / f'{material["id"]}.json')
            time.sleep(random.randint(1, 2))
        material['描述'] = material_info['description']
        material['类型'] = material_info['type']
        if material_info.get('source'):
            material['获取途径'] = [p['name'] for p in material_info['source']]  # type: ignore
        material['适用角色'] = [name for name, mats in avatar_materials.items() if material['id'] in mats]
    save_json(material_dict, DATA / '材料列表.json')
    print('>>>材料列表更新完成')


def _add_material_cost(total: dict[str, int], cost_items: dict[str, int] | None):
    """把一组 costItems 累加到材料 id -> 数量 的统计中。"""
    for material_id, count in (cost_items or {}).items():
        key = str(material_id)
        total[key] = total.get(key, 0) + int(count)


def _material_category(material: dict) -> str:
    """按原始材料数据的类型把材料分成面板需要的几类。"""
    material_type = material.get('type', '')
    rank = material.get('rank', 0)
    if material_type.startswith('localSpecialty'):
        return 'specialty'
    if material_type == 'characterAscensionMaterial':
        return 'gem'
    if material_type == 'characterLevelUpMaterial':
        return 'weekly' if rank >= 5 else 'boss'
    if material_type == 'characterTalentMaterial':
        return 'crown' if rank >= 5 else 'book'
    if material_type == 'characterandWeaponEnhancementMaterial':
        return 'common'
    return 'other'


def _prepare_material_families(material_items: dict[str, dict], material_groups: dict[str, list[str]]):
    """建立 材料名 -> 系列 的映射，并为分组表里缺失的新材料补一个系列。"""
    groups = {str(group_id): list(names) for group_id, names in material_groups.items()}
    name_to_id: dict[str, str] = {}
    for material_id, material in material_items.items():
        name_to_id.setdefault(material['name'], str(material_id))

    # 分组表里个别名字和材料表不一致（如「损毁机轴」与「毁损机轴」），
    # 用同类型、同后缀且同组内未使用的材料名修正。
    for group_id, names in groups.items():
        resolved: list[str] = []
        for name in names:
            if name in name_to_id:
                resolved.append(name)
                continue
            if not resolved:
                resolved.append(name)
                continue
            reference_type = material_items[name_to_id[resolved[-1]]].get('type')
            suffix = name[-2:]
            used_names = set(resolved)
            candidates = [
                item for item in material_items.values()
                if item.get('type') == reference_type
                and item['name'].endswith(suffix)
                and item['name'] not in used_names
            ]
            if candidates:
                best = max(
                    candidates,
                    key=lambda item: (
                        len(set(item['name']) & set(name)),
                        -abs(len(item['name']) - len(name)),
                    ),
                )
                resolved.append(best['name'])
                name_to_id.setdefault(best['name'], str(best['id']))
            else:
                resolved.append(name)
        groups[group_id] = resolved

    name_to_group: dict[str, str] = {}
    for group_id, names in groups.items():
        for name in names:
            if name in name_to_id:
                name_to_group.setdefault(name, group_id)

    for material_id, material in material_items.items():
        name = material['name']
        if name in name_to_group or _material_category(material) == 'other':
            continue
        suffix = name[-2:]
        candidates = [
            item for item in material_items.values()
            if item.get('type') == material.get('type')
            and item['name'].endswith(suffix)
            and item.get('rank', 0) <= 3
        ]
        if len(candidates) >= 2:
            group_id = f'auto:{material.get("type", "")}:{suffix}'
            if group_id not in groups:
                groups[group_id] = [
                    item['name'] for item in sorted(
                        candidates, key=lambda x: (-x.get('rank', 0), x['name'])
                    )
                ]
            name_to_group[name] = group_id
        else:
            group_id = f'single:{material_id}'
            groups[group_id] = [name]
            name_to_group[name] = group_id
    return groups, name_to_group, name_to_id


def _family_label(names_high_to_low: list[str], category: str) -> str:
    """给缩略面板里的系列起一个短名字，例如「公平」、徽记系列、燃愿玛瑙系列。"""
    top = names_high_to_low[0]
    if category == 'book' and '」' in top:
        return top[:top.index('」') + 1]
    if len(names_high_to_low) <= 1:
        return top
    if category == 'gem':
        return f'{top}系列'
    if category == 'common':
        suffix = commonprefix([name[::-1] for name in names_high_to_low])[::-1]
        if suffix.startswith('的'):
            suffix = suffix[1:]
        if len(suffix) >= 2:
            return f'{suffix}系列'
        prefix = commonprefix(names_high_to_low)
        if prefix.endswith('的'):
            prefix = prefix[:-1]
        if len(prefix) >= 2:
            return f'{prefix}系列'
    return f'{top}系列'


def _single_cells(totals: dict[str, int], categories: list[str],
                  material_items: dict[str, dict], reverse: bool = False) -> list[dict]:
    """生成一个个单独的材料格子（主面板、Lv80 的单件材料）。"""
    cells = []
    for category in categories:
        entries = []
        for material_id, count in totals.items():
            material = material_items.get(str(material_id))
            if material and _material_category(material) == category:
                entries.append((int(material.get('rank', 0)), str(material_id), count, material))
        entries.sort(key=lambda item: item[0], reverse=reverse)
        for _, _, count, material in entries:
            cells.append({
                'name':  material['name'],
                'count': str(count),
                'icon':  material.get('icon', ''),
            })
    return cells


def _family_cards(totals: dict[str, int], categories: list[str],
                  material_items: dict[str, dict], groups: dict[str, list[str]],
                  name_to_group: dict[str, str], name_to_id: dict[str, str],
                  span: int = 2) -> list[dict]:
    """把同一系列的材料合并为一张卡片，数量按稀有度从低到高用 / 连接。"""
    cards = []
    for category in categories:
        family_counts: dict[str, dict[str, int]] = {}
        for material_id, count in totals.items():
            material = material_items.get(str(material_id))
            if not material or _material_category(material) != category:
                continue
            family_id = name_to_group.get(material['name'])
            if family_id is None:
                family_id = f'single:{material_id}'
                groups.setdefault(family_id, [material['name']])
            family_counts.setdefault(family_id, {})[str(material_id)] = count

        for family_id, counts in family_counts.items():
            member_ids = [
                name_to_id[name] for name in groups.get(family_id, [])
                if name in name_to_id and name_to_id[name] in material_items
            ]
            # 按稀有度从低到高排序，面板上的 “/” 数量也按这个顺序显示
            member_ids.sort(key=lambda mid: (material_items[mid].get('rank', 0), int(mid)))
            if not member_ids:
                continue
            values = [counts.get(mid, 0) for mid in member_ids]
            if not any(values):
                continue
            names_high_to_low = [material_items[mid]['name'] for mid in reversed(member_ids)]
            top_material = material_items[member_ids[-1]]
            cards.append({
                'name':  _family_label(names_high_to_low, category),
                'count': '/'.join(str(value) for value in values) if len(values) > 1 else str(values[0]),
                'icon':  top_material.get('icon', ''),
                'span':  span,
            })
    return cards


def build_material_map_panels(chara: Character, material_items: dict[str, dict],
                              groups: dict[str, list[str]], name_to_group: dict[str, str],
                              name_to_id: dict[str, str]) -> dict[str, dict]:
    """根据一名角色的养成数据计算四个面板要显示的材料与数量。"""
    mora_icon = (material_items.get('202') or {}).get('icon', 'UI_ItemIcon_202')
    # ---------- 突破材料 Lv1 >>> Lv90 ----------
    ascension_totals: dict[str, int] = {}
    ascension_mora = 0
    for promote in chara.upgrade.promote:
        _add_material_cost(ascension_totals, promote.costItems)
        ascension_mora += promote.coinCost or 0
    ascension_cells = _single_cells(ascension_totals, ['specialty', 'boss'], material_items)
    ascension_cells += _single_cells(ascension_totals, ['gem'], material_items)
    ascension_cells += _single_cells(ascension_totals, ['common'], material_items)
    ascension_mora += CHARACTER_LEVELUP_MORA_TO_90
    ascension_cells.append({'name': '摩拉', 'count': str(ascension_mora), 'icon': mora_icon})
    hero_wit = material_items.get('104003') or next(
        (item for item in material_items.values() if item.get('name') == '大英雄的经验'), None
    )
    ascension_cells.append({
        'name':  '大英雄的经验',
        'count': str(CHARACTER_LEVELUP_HERO_WIT),
        'icon':  hero_wit.get('icon', '') if hero_wit else '',
    })

    # ---------- 天赋材料 A10-E10-Q10 ----------
    talent_totals: dict[str, int] = {}
    talent_mora = 0
    for talent in chara.talent.values():
        for promote in (talent.promote or {}).values():
            _add_material_cost(talent_totals, promote.costItems)
            talent_mora += promote.coinCost or 0
    talent_cells = [{'name': '摩拉', 'count': str(talent_mora), 'icon': mora_icon}]
    talent_cells += _single_cells(talent_totals, ['weekly'], material_items, reverse=True)
    talent_cells += _single_cells(talent_totals, ['crown'], material_items, reverse=True)
    talent_cells += _single_cells(talent_totals, ['book'], material_items)
    talent_cells += _single_cells(talent_totals, ['common'], material_items)

    # ---------- 突破到 80 级 ----------
    lv80_totals: dict[str, int] = {}
    for promote in chara.upgrade.promote:
        if promote.promoteLevel and promote.promoteLevel <= 5:
            _add_material_cost(lv80_totals, promote.costItems)
    lv80_items = [
        dict(cell, span=2)
        for cell in _single_cells(lv80_totals, ['specialty', 'boss'], material_items)
    ]
    lv80_items += _family_cards(
        lv80_totals, ['common', 'gem'], material_items,
        groups, name_to_group, name_to_id,
    )

    # ---------- 天赋 A1-E8-Q8：普攻 1 级，E/Q 各 8 级 ----------
    active_talents = []
    for talent in chara.talent.values():
        promotes = talent.promote or {}
        if any(promote.costItems for promote in promotes.values()):
            active_talents.append(talent)
    plan_totals: dict[str, int] = {}
    for talent in active_talents[1:]:
        for level, promote in (talent.promote or {}).items():
            try:
                level_number = int(level)
            except (TypeError, ValueError):
                continue
            if 2 <= level_number <= 8:
                _add_material_cost(plan_totals, promote.costItems)
    # 周本材料不是同系列的阶梯材料，逐项显示更准确
    plan_items = [
        dict(cell, span=2)
        for cell in _single_cells(plan_totals, ['weekly'], material_items, reverse=True)
    ]
    plan_items += _family_cards(
        plan_totals, ['book', 'common'], material_items,
        groups, name_to_group, name_to_id,
    )

    return {
        'ascension': {
            'title':    '突破材料',
            'subtitle': 'Lv1 >>> Lv90',
            'cells':    ascension_cells,
        },
        'talent': {
            'title':    '天赋材料',
            'subtitle': 'A10-E10-Q10',
            'cells':    talent_cells,
        },
        'lv80': {
            'title': 'Lv80',
            'items': lv80_items,
        },
        'talent_plan': {
            'title': 'A1-E8-Q8',
            'items': plan_items,
        },
    }


def update_material_map(force: bool = False):
    """为全部角色生成培养材料一图流，保存到 results/material_map。"""
    print('>>>[角色材料地图]开始更新')
    avatar_list_data = load_json(RAW / 'avatar_list.json')
    material_items = {
        str(material_id): material
        for material_id, material in load_json(RAW / 'materials.json')['items'].items()
    }
    groups, name_to_group, name_to_id = _prepare_material_families(
        material_items, load_json(DATA / '材料组.json')
    )
    MATERIAL_MAP_RESULT.mkdir(parents=True, exist_ok=True)
    skip_ids = {'10000117', '10000118'}
    source_files = [
        RAW / 'materials.json',
        DATA / '材料组.json',
        Path(__file__),
        Path(__file__).parent / 'draw_material_map.py',
    ]

    avatar_ids = [
        avatar_id for avatar_id in avatar_list_data
        if avatar_id not in skip_ids and (AVATAR_RAW / f'{avatar_id}.json').exists()
    ]
    generated = skipped = 0
    for index, avatar_id in enumerate(avatar_ids, 1):
        raw_path = AVATAR_RAW / f'{avatar_id}.json'
        chara = Character.model_validate_json(raw_path.read_text(encoding='utf-8'))
        save_path = MATERIAL_MAP_RESULT / f'{material_map_file_name(chara)}.png'
        if not force and save_path.exists():
            newest_dependency = max(
                [raw_path.stat().st_mtime] + [path.stat().st_mtime for path in source_files]
            )
            if save_path.stat().st_mtime >= newest_dependency:
                skipped += 1
                continue

        panels = build_material_map_panels(chara, material_items, groups, name_to_group, name_to_id)
        draw_material_map(chara, panels, save_path)
        generated += 1
        if index % 20 == 0:
            print(f'>>>[角色材料地图]进度 {index}/{len(avatar_ids)}')
    print(f'>>>角色材料地图更新完成：新生成 {generated} 张，跳过 {skipped} 张')


def update_weapon():
    """
    更新武器信息
    """
    weapon_list = load_json(RAW / 'weapon_list.json')
    prop_map = load_json(DATA / '属性Map.json')
    type_file = load_json(DATA / '类型.json')
    weapon_type_file = load_json(DATA / '武器类型.json')
    # weapon_info_file = load_json(DATA / '武器信息.json')
    weapon_list_file = load_json(DATA / '武器列表.json')
    for weapon_id, weapon_data in weapon_list.items():
        if weapon_id in ['310001', '310002', '320001', '320002', '330001', '330002', '340001', '340002', '350001', '350002']:
            return
        if not weapon_data['name']:
            continue
        if not (weapon_icon := RESOURCES / 'weapon' / f"{weapon_data['icon']}.png").exists():
            download_from_ambr(weapon_icon)
        data_save_path = DATA / 'weapon' / f'{weapon_id}.json'
        # 如果本地没有已下载的武器raw数据，则下载，否则读取本地
        if not (save_path := WEAPON_RAW / f'{weapon_id}.json').exists() or weapon_data.get('beta'):
            weapon_data = ambr_requests(WEAPON_INFO_API.format(weapon_id)) or {}
            save_json(weapon_data, save_path)
            time.sleep(1.5)
            need_update = True
        else:
            need_update = False
        if weapon_data['name'] not in weapon_list_file:
            weapon_list_file[weapon_data['name']] = [weapon_data['name']]

        weapon_type = weapon_data['type'] if weapon_data['type'] in {'单手剑', '双手剑', '长柄武器', '法器', '弓'} else \
            prop_map[weapon_data['type']]
        if weapon_data['name'] not in weapon_type_file:
            weapon_type_file[weapon_data['name']] = weapon_type
        if weapon_type not in type_file['武器']:
            type_file['武器'][weapon_type] = []
        if weapon_data['name'] not in type_file['武器'][weapon_type]:
            type_file['武器'][weapon_type].append(weapon_data['name'])

        # 如果没有这个武器的详细信息，或者需要更新，则更新
        if need_update or not data_save_path.exists():
            weapon_info = Weapon.model_validate_json(save_path.read_text(encoding='utf-8'))
            dict_data = weapon_info.save_data()
            if data_save_path.exists():
                old_data = load_json(data_save_path)
                dict_data['buff'] = old_data['buff']
            else:
                dict_data['buff'] = []

            # weapon_info_file[weapon_id] = dict_data
            save_json(dict_data, data_save_path)

            # save_json(weapon_info_file, DATA / '武器信息.json')
    save_json(weapon_list_file, DATA / '武器列表.json')
    save_json(type_file, DATA / '类型.json')
    save_json(weapon_type_file, DATA / '武器类型.json')
    print('>>>[武器信息]全部更新完成')


def update_artifact():
    """
    更新圣遗物信息
    """
    suit_list = load_json(RAW / 'artifact_suit_list.json')
    artifact_info_file = load_json(DATA / '圣遗物信息.json')
    artifact_list_file = load_json(DATA / '圣遗物列表.json')
    # 遍历圣遗物列表
    for suit_id, suit_data in suit_list.items():
        # print(f'>>>>>>更新[{suit_data["name"]}]信息')
        suit_save_path = DATA / 'artifact' / f'{suit_id}.json'
        # 如果圣遗物别名列表中没有这个圣遗物套装，则添加进去
        if suit_data['name'] not in artifact_list_file:
            artifact_list_file[suit_data['name']] = [suit_data['name']]

        # 如果本地没有已下载的圣遗物套装raw数据，则下载，否则读取本地
        if not (save_path := ARTIFACT_RAW / f'{suit_id}.json').exists():
            suit_info = ambr_requests(ARTIFACT_INFO_API.format(suit_id)) or {}
            save_json(suit_info, save_path)
            time.sleep(1.5)
        else:
            suit_info = load_json(save_path)

        if suit_save_path.exists():
            suit_data = load_json(suit_save_path)
        else:
            suit_data = {
                'id': suit_id,
                'name': suit_info['name'],
                'short_name': suit_info['name'][:2],
                'level_list': suit_info['levelList'],
                'icon': suit_info['icon'],
                'part_list': {},
                'buff': []
            }

        # 遍历套装的圣遗物散件，如果没有散件数据，则添加进去
        for part_type, artifact in suit_info['suit'].items():
            artifact_icon = artifact['icon']
            if not (icon_file := RESOURCES / 'artifact' / f'{artifact_icon}.png').exists():
                download_from_ambr(icon_file)
            if artifact_icon not in artifact_info_file:
                artifact_info_file[artifact_icon] = {
                    'name': artifact['name'],
                    'suit_id': suit_info['id'],
                    'suit_name': suit_info['name'],
                    'part': ARTIFACT_PART_MAP[part_type]
                }
            if artifact_icon not in suit_data['part_list']:
                suit_data['part_list'][artifact_icon] = {
                    'name': artifact['name'],
                    'part': ARTIFACT_PART_MAP[part_type]
                }
        save_json(suit_data, suit_save_path)
    save_json(artifact_list_file, DATA / '圣遗物列表.json')
    save_json(artifact_info_file, DATA / '圣遗物信息.json')
    print('>>>圣遗物信息更新完成')


def update_monster():
    """
    更新原魔信息
    """
    monster_list = load_json(RAW / 'monster_list.json')
    monster_alias_list = load_json(DATA / '原魔列表.json')

    for monster_id, monster_data in monster_list.items():
        if monster_data['type'] in ['AVIARY', 'ANIMAL', 'FISH', 'CRITTER']:
            continue
        raw_data_file_path = MONSTER_RAW / f'{monster_id}.json'
        map_img_path = MONSTER_MAP_RESULT / f"{monster_data['name']}.jpg"
        if monster_data['name'] not in monster_alias_list:
            monster_alias_list[monster_data['name']] = [monster_data['name']]

        need_update = False
        if not map_img_path.exists():
            need_update = True
        if not raw_data_file_path.exists():
            save_json(ambr_requests(MONSTER_INFO_API.format(monster_id)), raw_data_file_path)
            time.sleep(1)
            need_update = True
        elif monster_data.get('beta'):
            new_data = ambr_requests(MONSTER_INFO_API.format(monster_id))
            old_data = load_json(raw_data_file_path)
            if new_data != old_data:
                save_json(new_data, raw_data_file_path)
                need_update = True
            time.sleep(1)

        if need_update:
            monster_info = Monster.model_validate_json(raw_data_file_path.read_text(encoding='utf-8'))
            draw_monster_map(monster_info)

    save_json(monster_alias_list, DATA / '原魔列表.json')
    update_monster_material()


MONSTER_SKIP_TYPES = {'AVIARY', 'ANIMAL', 'FISH', 'CRITTER'}
MONSTER_STAT_HEADER = [
    'HP', 'ATK', 'Shields',
    '2P HP', '2P ATK', '2P Shields',
    '3P HP', '3P ATK', '3P Shields',
    '4P HP', '4P ATK', '4P Shields',
]
MONSTER_RESISTANCE_KEYS = [
    'physicalSubHurt', 'fireSubHurt', 'grassSubHurt', 'waterSubHurt',
    'elecSubHurt', 'windSubHurt', 'iceSubHurt', 'rockSubHurt',
]
MONSTER_STAT_LEVELS = [1] + list(range(5, 101, 5))


def _monster_stat_row(hp_prop: dict, atk_prop: dict, curve: dict, level: int) -> list[str]:
    """按旧版原魔材料.json的列顺序生成一行等级属性。"""
    curve_infos = curve[str(level)]['curveInfos']
    hp = hp_prop['initValue'] * curve_infos[hp_prop['type']]
    atk = atk_prop['initValue'] * curve_infos[atk_prop['type']]
    return [
        str(round(hp)), str(round(atk)), '100%',
        str(round(hp * 1.5)), str(round(atk * 1.1)), '150%',
        str(round(hp * 2)), str(round(atk * 1.25)), '170%',
        str(round(hp * 2.5)), str(round(atk * 1.4)), '200%',
    ]


def update_monster_material():
    """
    根据安柏计划的原魔原始数据，更新 原魔材料.json，并同步整理 原魔列表.json。
    """
    monster_list = load_json(RAW / 'monster_list.json')
    monster_curve = load_json(RAW / 'monster_curve.json')
    old_material_data = load_json(DATA / '原魔材料.json')
    old_alias_list = load_json(DATA / '原魔列表.json')

    # 旧文件里已经有图标路径的材料继续沿用，新材料的图标使用安柏资源地址
    old_icon_paths: dict[str, str] = {}
    for old_entry in old_material_data.values():
        for material_name, value in old_entry.items():
            if material_name in ('Level', 'defend') or material_name.startswith('Lv'):
                continue
            if isinstance(value, list) and value:
                old_icon_paths.setdefault(material_name, value[0])

    ids_by_name: dict[str, list[str]] = {}
    for monster_id, monster in monster_list.items():
        if monster.get('type') in MONSTER_SKIP_TYPES:
            continue
        ids_by_name.setdefault(monster['name'], []).append(monster_id)

    alias_list: dict[str, list[str]] = {}
    monster_material_data: dict[str, dict] = {}
    for name, monster_ids in ids_by_name.items():
        alias_list[name] = old_alias_list.get(name, [name])

        entries: list[dict] = []
        for monster_id in monster_ids:
            raw_path = MONSTER_RAW / f'{monster_id}.json'
            if raw_path.exists():
                entries.extend(load_json(raw_path).get('entries', {}).values())
        if not entries:
            print(f'>>>>>>原魔[{name}]缺少原始数据，已跳过材料数据生成')
            continue

        # 有掉落数据的通常就是常规形态；没有掉落时取第一个有属性数据的形态
        main_entry = next((entry for entry in entries if entry.get('reward')), None)
        if main_entry is None:
            main_entry = next((entry for entry in entries if entry.get('prop')), None)
        if main_entry is None:
            print(f'>>>>>>原魔[{name}]缺少属性数据，已跳过材料数据生成')
            continue

        # 同一个原魔的多个形态可能有不同掉落，合并去重并取最高稀有度
        rewards: dict[str, dict] = {}
        for entry in entries:
            for reward in (entry.get('reward') or {}).values():
                current = rewards.get(reward['name'])
                if current is None or reward.get('rank', 0) > current.get('rank', 0):
                    rewards[reward['name']] = reward

        entry_data: dict = {}
        for material_name, reward in rewards.items():
            icon_path = old_icon_paths.get(material_name)
            if not icon_path and reward.get('icon'):
                icon_path = ASSETS_API.format(reward['icon'])
            rank = reward.get('rank', 1)
            entry_data[material_name] = [icon_path or '', f'/img/back/item/{rank}star.png']

        entry_data['Level'] = MONSTER_STAT_HEADER
        props = {prop['propType']: prop for prop in main_entry['prop']}
        hp_prop = props['FIGHT_PROP_BASE_HP']
        atk_prop = props['FIGHT_PROP_BASE_ATTACK']
        def_prop = props['FIGHT_PROP_BASE_DEFENSE']
        for level in MONSTER_STAT_LEVELS:
            entry_data[f'Lv{level}'] = _monster_stat_row(hp_prop, atk_prop, monster_curve, level)

        resistances = main_entry.get('resistance') or {}
        defend = [
            str(round(hp_prop['initValue'])),
            str(round(atk_prop['initValue'])),
            str(round(def_prop['initValue'])),
        ]
        for key in MONSTER_RESISTANCE_KEYS:
            value = resistances.get(key, 0)
            defend.append('免疫' if value >= 0.999 else f'{round(value * 100)}%')
        entry_data['defend'] = defend
        monster_material_data[name] = entry_data

    save_json(alias_list, DATA / '原魔列表.json')
    save_json(monster_material_data, DATA / '原魔材料.json')
    print(f'>>>原魔材料更新完成：{len(alias_list)} 个原魔，{len(monster_material_data)} 条材料数据')
