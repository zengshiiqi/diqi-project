export interface BBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface Detection {
  organism_id: string;
  name_cn: string;
  name_scientific: string;
  confidence: number;
  bbox: BBox;
}

export interface DetectResponse {
  image_id: string;
  filename: string;
  detections: Detection[];
  image_with_boxes: string | null;
}

export interface Taxonomy {
  phylum: string;
  class_name: string;
  order: string;
  family: string;
}

export interface Characteristics {
  body_size: string;
  color_desc: string;
  habitat: string;
  sensitivity: string;
}

export interface Ecology {
  feeding: string;
  reproduction: string;
  distribution: string;
}

export interface OrganismDetail {
  organism_id: string;
  name_cn: string;
  name_scientific: string;
  taxonomy: Taxonomy;
  characteristics: Characteristics;
  ecology: Ecology;
  image_url: string;
  reference: string;
  color: string;
}

export interface OrganismSummary {
  organism_id: string;
  name_cn: string;
  name_scientific: string;
  color: string;
}

export type AppView = 'upload' | 'result';
