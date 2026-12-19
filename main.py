from update import (
    update_material,
    update_character,
    update_monster,
    update_constant,
    update_artifact,
    update_weapon,
    update_material_map)

def main():
    update_constant()
    update_character()
    update_weapon()
    update_monster()
    update_artifact()
    update_material()
    update_material_map()


if __name__ == '__main__':
    main()
