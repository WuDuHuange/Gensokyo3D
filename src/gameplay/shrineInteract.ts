export interface OmikujiEntry {
  id: string;
  rank: string;
  title: string;
  poem: string;
  advice: string;
}

export interface CheckinEntry {
  id: string;
  name: string;
  subtitle: string;
  description: string;
  nightNote: string;
}

export interface NoticeEntry {
  title: string;
  body: string;
}

export interface ShrineCopyData {
  regionId: string;
  regionName: string;
  omikuji: OmikujiEntry[];
  checkins: CheckinEntry[];
  noticeBoard: NoticeEntry[];
}

export interface CameraPreset {
  id: string;
  pos: [number, number, number];
  target: [number, number, number];
}

export const SHRINE_CAMERA_PRESETS: Record<string, CameraPreset> = {
  checkin_torii: {
    id: 'checkin_torii',
    pos: [9.5, 4.8, 24.0],
    target: [0, 3.2, 12.0],
  },
  checkin_lanterns: {
    id: 'checkin_lanterns',
    pos: [6.5, 3.2, 13.5],
    target: [0, 2.4, 3.0],
  },
  checkin_saisenbako: {
    id: 'checkin_saisenbako',
    pos: [3.2, 2.6, 8.2],
    target: [0, 2.1, 2.0],
  },
  checkin_veranda: {
    id: 'checkin_veranda',
    pos: [10.5, 3.8, 4.5],
    target: [0, 2.2, 0.5],
  },
  checkin_sakura: {
    id: 'checkin_sakura',
    pos: [22.0, 9.2, -19.5],
    target: [0, 1.5, 10.0],
  },
  checkin_stairs: {
    id: 'checkin_stairs',
    pos: [3.8, -10.8, 79.5],
    target: [0, -3.5, 34.0],
  },
  checkin_pond: {
    id: 'checkin_pond',
    pos: [-27.5, 3.8, 10.5],
    target: [-19.5, -0.3, 2.5],
  },
  checkin_storehouse: {
    id: 'checkin_storehouse',
    pos: [-17.5, 3.2, -1.0],
    target: [-10.5, 1.8, -6.2],
  },
  checkin_village_gate: {
    id: 'checkin_village_gate',
    pos: [126.2, -13.0, 361.2],
    target: [120.0, -15.2, 374.5],
  },
  checkin_village_street: {
    id: 'checkin_village_street',
    pos: [121.4, -15.2, 372.8],
    target: [120.0, -15.8, 396.0],
  },
  // Adopted Yan §8.3 fallback framing (3 deg vertical margin for belltower spire)
  checkin_village_belltower: {
    id: 'checkin_village_belltower',
    pos: [129.6, -10.6, 436.2],
    target: [120.0, -12.4, 424.0],
  },
  checkin_village_well: {
    id: 'checkin_village_well',
    pos: [121.9, -15.0, 419.6],
    target: [126.0, -16.2, 411.8],
  },
  checkin_misty_lake: {
    id: 'checkin_misty_lake',
    pos: [242.0, -12.0, 548.0],
    target: [435.0, -6.0, 535.0],
  },
  checkin_sdm_gate: {
    id: 'checkin_sdm_gate',
    pos: [396.0, -11.5, 544.0],
    target: [428.0, -10.5, 535.0],
  },
  checkin_sdm_courtyard: {
    id: 'checkin_sdm_courtyard',
    pos: [418.0, -11.5, 548.0],
    target: [452.0, -8.0, 535.0],
  },
  checkin_sdm_clocktower: {
    id: 'checkin_sdm_clocktower',
    pos: [416.0, -10.5, 535.0],
    target: [456.0, 6.0, 535.0],
  },
};

const DEFAULT_COPY: ShrineCopyData = {
  regionId: 'hakurei-shrine',
  regionName: '博丽神社',
  omikuji: [
    {
      id: 'omikuji_01',
      rank: '大吉',
      title: '风清云朗',
      poem: '东山晓雾散朱扉，落樱满袖客忘归。',
      advice: '今日诸事顺遂，若顺手往赛钱箱多添一枚硬币，巫女心情会很好。',
    },
    {
      id: 'omikuji_02',
      rank: '中吉',
      title: '茶烟袅袅',
      poem: '参道苔深石灯明，廊前静听松涛声。',
      advice: '适合在回廊晒太阳喝粗茶，傍晚前后可能偶遇来蹭饭的熟人。',
    },
    {
      id: 'omikuji_03',
      rank: '小吉',
      title: '落英微风',
      poem: '一阵山风拂纸垂，半盏清茶待月回。',
      advice: '平稳安宁的一天，走石阶时留心脚下青苔与打盹的妖怪。',
    },
    {
      id: 'omikuji_04',
      rank: '末吉',
      title: '微云待晴',
      poem: '雾起林深路未明，且停脚步听铃鸣。',
      advice: '不宜远行迷途竹林，留在境内赏樱反倒会有意外收获。',
    },
    {
      id: 'omikuji_05',
      rank: '凶',
      title: '异变前兆',
      poem: '晚霞忽染山头红，铃声急处起妖风。',
      advice: '切忌在神社乱扔垃圾或招惹红白巫女，速去参拜化解吧。',
    },
  ],
  checkins: [
    {
      id: 'checkin_torii',
      name: '朱漆大鸟居',
      subtitle: '幻想乡东缘之门',
      description: '矗立在参道尽头的明神式朱漆鸟居，穿过此处便正式踏入博丽神社境内。',
      nightNote: '夜色下朱漆沉静，微风吹动注连绳上的纸垂沙沙作响。',
    },
    {
      id: 'checkin_lanterns',
      name: '石灯笼参道',
      subtitle: '古杉掩映石板路',
      description: '青苔斑驳的花岗岩石灯笼沿参道排列，两侧高耸的古杉隔绝了尘世喧嚣。',
      nightNote: '入夜后暖黄灯火次第亮起，是最适合散步的时刻。',
    },
    {
      id: 'checkin_saisenbako',
      name: '拜殿赛钱箱',
      subtitle: '常年空荡的木箱',
      description: '摆在拜殿正中的厚重木质赛钱箱，上方悬着黄铜大铃与红白摇铃绳。',
      nightNote: '门廊两盏和纸吊灯照亮赛钱箱，仿佛在静静期待深夜参拜客。',
    },
    {
      id: 'checkin_veranda',
      name: '朱漆木回廊',
      subtitle: '喝茶闲聊的老地方',
      description: '环绕主殿的高架木廊，常有人在此饮茶赏景、举办突如其来的宴会。',
      nightNote: '障子门后透出柔和暖光，廊下晚风带着草木清香。',
    },
    {
      id: 'checkin_sakura',
      name: '后山樱花林',
      subtitle: '俯瞰境内的粉云',
      description: '神社后坡成片的古樱树，花瓣随山风飘落至屋檐与参道之上。',
      nightNote: '月色洒在夜樱枝头，远处山谷隐约可见幻想乡的灯火。',
    },
  ],
  noticeBoard: [
    {
      title: '境内参拜须知',
      body: '本神社无固定神职人员坐班，参拜请自便，赛钱箱谢绝赊账。',
    },
  ],
};

export async function loadShrineCopy(): Promise<ShrineCopyData> {
  try {
    const res = await fetch('./assets/data/hakurei_shrine_copy.json');
    if (!res.ok) return DEFAULT_COPY;
    const parsed = (await res.json()) as Partial<ShrineCopyData>;
    return {
      regionId: parsed.regionId ?? DEFAULT_COPY.regionId,
      regionName: parsed.regionName ?? DEFAULT_COPY.regionName,
      omikuji: parsed.omikuji?.length ? parsed.omikuji : DEFAULT_COPY.omikuji,
      checkins: parsed.checkins?.length ? parsed.checkins : DEFAULT_COPY.checkins,
      noticeBoard: parsed.noticeBoard?.length ? parsed.noticeBoard : DEFAULT_COPY.noticeBoard,
    };
  } catch {
    return DEFAULT_COPY;
  }
}
