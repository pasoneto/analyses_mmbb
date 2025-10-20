library(dplyr)
library(data.table)
library(ggplot2)

df = fread("../../../../data/processed/final_movement_features/final_movement_features.csv")

only_bpms = df %>%
  filter(feature == "originalbpm") %>%
  select(stimulus, feature, bpm_segment, value) %>%
  distinct(stimulus, bpm_segment, value)

colnames(only_bpms) = c("stimulus", "bpm_segment", "original_bpm")

df = df %>%
  filter(feature != "originalbpm")

df = merge(df, only_bpms, by.x = c("stimulus", "bpm_segment"), by.y = c("stimulus", "bpm_segment"), all.x = TRUE) #write.csv(df, "./test.csv")

#Removing NaNs for stimuli without bpm
df$original_bpm[is.na(df$original_bpm)] <- 0
df$original_bpm = as.numeric(df$original_bpm)
df = df %>%
  mutate(original_bpm = sapply(original_bpm, function(x) {
    c(0, 80, 100, 133)[which.min(abs(c(0, 80, 100, 133) - x))]
  }))

df %>%
  filter(feature == "rms") %>%
  ggplot(aes(x = dance_type, y = as.numeric(value)))+
     #facet_wrap(~feature)+
     geom_boxplot()

ggsave("./rms.png")

df %>%
  filter(feature == "phaseConsistency") %>%
  ggplot(aes(x = dance_type, y = as.numeric(value)))+
     geom_boxplot()

ggsave("./phase_consistency.png")

df %>%
  filter(feature == "strength") %>%
  ggplot(aes(x = dance_type, y = as.numeric(value)))+
     geom_boxplot()

ggsave("./strength.png")

#[1] "V1"                     "userID"                 "stimulus"              
#[4] "startDateJATOS"         "original_bpm_segment_1" "original_bpm_segment_2"
#[7] "original_bpm_segment_3" "feature"                "value"                 
#[10] "bpm_segment"            "metric_level"           "dance_type"            

#[1] "ed"               "periodVal"        "rms"              "strength"        
#[5] "phaseConsistency" "proportion"      

df %>%
  filter(feature == "proportion") %>%
  ggplot(aes(x = as.factor(metric_level), y = as.numeric(value)))+
     facet_wrap(~as.factor(original_bpm))+
     geom_boxplot()

ggsave("./sync_power.png")

df %>%
  filter(feature == "periodVal") %>%
  ggplot(aes(x = as.factor(original_bpm), y = as.numeric(value)))+
     geom_boxplot()

ggsave("./boxplot_tempo_per_segment.png")

df %>%
  filter(feature == "periodVal") %>%
  ggplot(aes(x = as.numeric(value), fill = as.factor(original_bpm)))+
     facet_wrap(~as.factor(original_bpm))+
     geom_density(alpha = 0.5)

ggsave("./density_tempo_per_segment.png")

df %>%
  filter(feature == "ed") %>%
  ggplot(aes(x = as.factor(original_bpm), y = as.numeric(value)))+
     geom_boxplot()

ggsave("./ed_per_bpm.png")

df %>%
  filter(feature == "ed") %>%
  ggplot(aes(x = dance_type, y = as.numeric(value)))+
     geom_boxplot()

ggsave("./ed_per_activity.png")

df %>%
  filter(feature == "strength") %>%
  ggplot(aes(x = dance_type, y = as.numeric(value)))+
     geom_boxplot()

ggsave("./strength_per_activity.png")

df %>%
  filter(feature == "strength") %>%
  ggplot(aes(x = as.factor(original_bpm), y = as.numeric(value)))+
     geom_boxplot()

ggsave("./strength_per_bpm.png")


df %>%
  filter(feature == "phaseConsistency") %>%
  ggplot(aes(x = as.factor(original_bpm), y = as.numeric(value)))+
     geom_boxplot()

ggsave("./phase_consistency_bpm.png")

df %>%
  filter(feature == "phaseConsistency") %>%
  ggplot(aes(x = as.factor(dance_type), y = as.numeric(value)))+
     geom_boxplot()

ggsave("./phase_consistency_activity.png")
