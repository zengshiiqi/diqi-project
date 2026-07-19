export interface BBox {
  x: number; y: number; width: number; height: number;
}

export interface Detection {
  organism_id: string;
  name_cn: string; name_scientific: string;
  confidence: number; bbox: BBox;
  l2_status?: string; l2_name_cn?: string;
  l2_confidence?: number;
  l3_status?: string; l3_name_cn?: string;
  l3_confidence?: number;
}

export interface DetectResponse {
  image_id: string; filename: string;
  detections: Detection[]; image_with_boxes: string | null;
}

export interface Taxonomy {
  kingdom: string; phylum: string; class: string;
  order: string; family: string; genus: string; species: string;
}

export interface Characteristics {
  body_size: string; color_desc: string;
  habitat: string; sensitivity: string;
}

export interface Ecology {
  feeding: string; reproduction: string; distribution: string;
}

export interface HarmItem { icon: string; text: string; }

export interface OrganismDetail {
  organism_id: string; name_cn: string; name_scientific: string;
  taxonomy: Taxonomy; characteristics: Characteristics;
  ecology: Ecology; image_url: string; reference: string;
  color: string; morphology: string[]; habits: string[];
  habitat_tags: string[]; distribution_text: string; harm: HarmItem[];
}

export type AppView = 'upload' | 'result' | 'detail';
