#ifndef INIT_H_
#define INIT_H_

#include "stm32f769xx.h"
#include "stm32f7xx_hal.h"
#include "uart.h"
#include "stm32f769i_discovery_sdram.h"   // template BSP: BSP_SDRAM_Init(), SDRAM_DEVICE_ADDR
#include "rp_config.h"              	  // RoomPrint settings

// Mic handles, [0] TL, [1] RT, [2] BL, [3] BR
extern DFSDM_Channel_HandleTypeDef hChan[4];
extern DFSDM_Filter_HandleTypeDef hFilt[4];
extern DMA_HandleTypeDef hDma[4];

//Function Prototypes
void SystemClock_Config(void);
void CPU_CACHE_Enable(void);
void Sys_Init(void);
void Clock_Inits(void);

void Audio_Clock_Config(void);
void Mic_GPIO_Init(void);
void Mic_DMA_Init(void);
void Mic_Configure(void);

#endif
