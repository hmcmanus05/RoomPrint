#include "init.h"

/**
  * @brief  System Clock Configuration
  *         The system Clock is configured as follow :
  *            System Clock source            = PLL (HSE)
  *            SYSCLK(Hz)                     = 216000000
  *            HCLK(Hz)                       = 216000000
  *            AHB Prescaler                  = 1
  *            APB1 Prescaler                 = 4
  *            APB2 Prescaler                 = 2
  *            HSE Frequency(Hz)              = 25000000
  *            PLL_M                          = 25
  *            PLL_N                          = 432
  *            PLL_P                          = 2
  *            PLL_Q                          = 9
  *            PLL_R                          = 7
  *            VDD(V)                         = 3.3
  *            Main regulator output voltage  = Scale1 mode
  *            Flash Latency(WS)              = 7
  * @param  None
  * @retval None
  */
void SystemClock_Config(void) {
  RCC_ClkInitTypeDef RCC_ClkInitStruct;
  RCC_OscInitTypeDef RCC_OscInitStruct;
  HAL_StatusTypeDef ret = HAL_OK;

  /* Enable HSE Oscillator and activate PLL with HSE as source */
  RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSE;
  RCC_OscInitStruct.HSEState = RCC_HSE_ON;
  RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
  RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSE;
  RCC_OscInitStruct.PLL.PLLM = 25;
  RCC_OscInitStruct.PLL.PLLN = 432;
  RCC_OscInitStruct.PLL.PLLP = RCC_PLLP_DIV2;
  RCC_OscInitStruct.PLL.PLLQ = 9;
  RCC_OscInitStruct.PLL.PLLR = 7;

  ret = HAL_RCC_OscConfig(&RCC_OscInitStruct);
  if(ret != HAL_OK) {
    while(1) { ; }
  }

  /* Activate the OverDrive to reach the 216 MHz Frequency */
  ret = HAL_PWREx_EnableOverDrive();
  if(ret != HAL_OK) {
    while(1) { ; }
  }

  /* Select PLL as system clock source and configure the HCLK, PCLK1 and PCLK2 clocks dividers */
  RCC_ClkInitStruct.ClockType = (RCC_CLOCKTYPE_SYSCLK | RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2);
  RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
  RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV1;
  RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV4;
  RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV2;

  ret = HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_7);
  if(ret != HAL_OK) {
    while(1) { ; }
  }
}

// Enables CPU Instruction and Data Caches
void CPU_CACHE_Enable(void) {
  /* Enable I-Cache */
  SCB_EnableICache();

  /* Enable D-Cache */
  SCB_EnableDCache();
}

// Unified System Initialization (equivalent of current MPS Sys_Init())
void Sys_Init(void) {
	//Initialize the system
	CPU_CACHE_Enable();		// Enable CPU Caching
	HAL_Init();				// Initialize HAL
	SystemClock_Config(); 	// Configure the system clock to 216 MHz
	Audio_Clock_Config();	// RoomPrint: 49.14 MHz audio clock for the mics
	Clock_Inits();

	/* UART configured as follows:
		- Word Length = 8 Bits
		- Stop Bit = No Stop bits
		- Parity = None
		- BaudRate = 921600 baud (RoomPrint: was 115200; must match BAUD in capture_wav.py)
		- Hardware flow control disabled (RTS and CTS signals)
	*/
	initUart(&USB_UART, 921600, USART1);
	setbuf(stdout, NULL);

	// RoomPrint capture hardware. Order matters: the SDRAM driver claims DMA2 Stream0
	// for itself, so the mic DMA is set up after it and takes that stream over.
	BSP_SDRAM_Init();		// 16 MB external SDRAM at SDRAM_DEVICE_ADDR (recording buffer)
	Mic_GPIO_Init();
	Mic_DMA_Init();
	Mic_Configure();		// DFSDM set up once; captures only start and stop the filters
}

// Initializes clocks for various peripherals. Some might need to be added!
void Clock_Inits(void) {
	// Clock all GPIO ports and Timers.
	__HAL_RCC_GPIOA_CLK_ENABLE();
	__HAL_RCC_GPIOB_CLK_ENABLE();
	__HAL_RCC_GPIOC_CLK_ENABLE();
	__HAL_RCC_GPIOD_CLK_ENABLE();
	__HAL_RCC_GPIOE_CLK_ENABLE();
	__HAL_RCC_GPIOF_CLK_ENABLE();
	__HAL_RCC_GPIOG_CLK_ENABLE();
	__HAL_RCC_GPIOH_CLK_ENABLE();
	__HAL_RCC_GPIOI_CLK_ENABLE();
	__HAL_RCC_GPIOJ_CLK_ENABLE();
	__HAL_RCC_GPIOK_CLK_ENABLE();
	__HAL_RCC_SYSCFG_CLK_ENABLE();
	__HAL_RCC_TIM1_CLK_ENABLE();
	__HAL_RCC_TIM2_CLK_ENABLE();
	__HAL_RCC_TIM3_CLK_ENABLE();
	__HAL_RCC_TIM4_CLK_ENABLE();
	__HAL_RCC_TIM5_CLK_ENABLE();
	__HAL_RCC_TIM6_CLK_ENABLE();
	__HAL_RCC_TIM7_CLK_ENABLE();
	__HAL_RCC_TIM8_CLK_ENABLE();
	__HAL_RCC_TIM9_CLK_ENABLE();
	__HAL_RCC_TIM10_CLK_ENABLE();
	__HAL_RCC_TIM11_CLK_ENABLE();
	__HAL_RCC_TIM12_CLK_ENABLE();
	__HAL_RCC_TIM13_CLK_ENABLE();
	__HAL_RCC_TIM14_CLK_ENABLE();

	// Enable SPI2 clock
	__HAL_RCC_SPI2_CLK_ENABLE();

	// ADC and DAC
	__HAL_RCC_DAC_CLK_ENABLE();
	__HAL_RCC_ADC1_CLK_ENABLE();
	__HAL_RCC_ADC2_CLK_ENABLE();
	__HAL_RCC_ADC3_CLK_ENABLE();

	// DMA Clocks
	__HAL_RCC_DMA1_CLK_ENABLE();
	__HAL_RCC_DMA2_CLK_ENABLE();

	// JPEG Clock
	__HAL_RCC_JPEG_CLK_ENABLE();

	// DMA2D Clock
	__HAL_RCC_DMA2D_CLK_ENABLE();

	// DFSDM1 Clock (Microphones)
	__HAL_RCC_DFSDM1_CLK_ENABLE();
}

//RP CAPTURE SPECIFIC INIT
//Everything above comes from the uProcSys template except:
//	- DFSDM1 clock enable at the end of Clock_Inits()
//	- UART baud rate in Sys_Init() raised from 115200 to 921600
//	- Audio_Clock_Config() and the SDRAM/mic init calls in Sys_Init()
//-----------------------------------------------------------------------------------------------------------

//Mic handles, order [0] top-left, [1] top-right, [2] bottom-left, [3] bottom-right
DFSDM_Channel_HandleTypeDef hChan[4];
DFSDM_Filter_HandleTypeDef  hFilt[4];
DMA_HandleTypeDef           hDma[4];


//Audio clock for DFSDM1, reuses the RoomPrint SAI clock values (N = 344, Q = 7, DivQ = 1)
//PLLI2S is used instead of PLLSAI as the Disco's PLLSAI is busy, and DFSDM only accepts
//an SAI clock, so the SAI2 clock line acts as a relay (SAI2 itself is never started)
void Audio_Clock_Config(void) {
	RCC_PeriphCLKInitTypeDef clk = {0};
	clk.PeriphClockSelection      = RCC_PERIPHCLK_SAI2 | RCC_PERIPHCLK_DFSDM1_AUDIO;
	clk.Sai2ClockSelection        = RCC_SAI2CLKSOURCE_PLLI2S;
	clk.Dfsdm1AudioClockSelection = RCC_DFSDM1AUDIOCLKSOURCE_SAI2;
	clk.PLLI2S.PLLI2SN            = 344;
	clk.PLLI2S.PLLI2SQ            = 7;
	clk.PLLI2SDivQ                = 1;
	HAL_RCCEx_PeriphCLKConfig(&clk);
}

//All 4 mics use one clock pin, and each pair of mics shares a data pin
//PD3 = CKOUT (all mics), PC3 = DATIN1 (top mics), PC11 = DATIN5 (bottom mics)
void Mic_GPIO_Init(void) {
	GPIO_InitTypeDef gpio = {0};
	gpio.Mode      = GPIO_MODE_AF_PP;
	gpio.Speed     = GPIO_SPEED_FREQ_VERY_HIGH;
	gpio.Alternate = GPIO_AF3_DFSDM1;

	gpio.Pin = GPIO_PIN_3;
	HAL_GPIO_Init(GPIOD, &gpio);

	gpio.Pin = GPIO_PIN_3 | GPIO_PIN_11;
	HAL_GPIO_Init(GPIOC, &gpio);
}

//One circular DMA stream per mic, all on DMA 2 channel 8
//Stream0 = Mic0, Stream5 = Mic1, Stream6 = Mic2, Stream7 = Mic3
//Must run after BSP_SDRAM_Init() since the SDRAM driver also claims Stream0
void Mic_DMA_Init(void) {
	DMA_Stream_TypeDef *const stream[4] = {DMA2_Stream0, DMA2_Stream5, DMA2_Stream6, DMA2_Stream7};
	const IRQn_Type irq[4] = {DMA2_Stream0_IRQn, DMA2_Stream5_IRQn, DMA2_Stream6_IRQn, DMA2_Stream7_IRQn};

	for(int i = 0; i < 4; i++){
		hDma[i].Instance                 = stream[i];
		hDma[i].Init.Channel             = DMA_CHANNEL_8;
		hDma[i].Init.Direction           = DMA_PERIPH_TO_MEMORY;
		hDma[i].Init.MemInc              = DMA_MINC_ENABLE;
		hDma[i].Init.PeriphDataAlignment = DMA_PDATAALIGN_WORD;
		hDma[i].Init.MemDataAlignment    = DMA_MDATAALIGN_WORD;
		hDma[i].Init.Mode                = DMA_CIRCULAR;
		hDma[i].Init.Priority            = DMA_PRIORITY_HIGH;
		HAL_DMA_Init(&hDma[i]);

		//Link each stream
		__HAL_LINKDMA(&hFilt[i], hdmaReg, hDma[i]);

		//Equal priority so the mic callbacks never interrupt each other
		HAL_NVIC_SetPriority(irq[i], 1, 0);
		HAL_NVIC_EnableIRQ(irq[i]);
	}
}

//DFSDM channels and filters, settings come from rp_config.h:
void Mic_Configure(void) {
	//Channel order matches the handles: 1 and 0 read PC3 (top mics), 5 and 4 read PC11 (bottom mics)
	const uint32_t channel[4] = { DFSDM_CHANNEL_1, DFSDM_CHANNEL_0, DFSDM_CHANNEL_5, DFSDM_CHANNEL_4 };
	DFSDM_Channel_TypeDef *const cInst[4] = { DFSDM1_Channel1, DFSDM1_Channel0, DFSDM1_Channel5, DFSDM1_Channel4 };
	DFSDM_Filter_TypeDef *const fInst[4] = { DFSDM1_Filter0, DFSDM1_Filter1, DFSDM1_Filter2, DFSDM1_Filter3 };

	for(int i = 0; i < 4; i++){
		//Channel: mic clock comes from the audio clock / CKOUT_DIV
		hChan[i].Instance                      = cInst[i];
		hChan[i].Init.OutputClock.Activation   = ENABLE;
		hChan[i].Init.OutputClock.Selection    = DFSDM_CHANNEL_OUTPUT_CLOCK_AUDIO;
		hChan[i].Init.OutputClock.Divider      = CKOUT_DIV;
		hChan[i].Init.Input.Multiplexer        = DFSDM_CHANNEL_EXTERNAL_INPUTS;
		hChan[i].Init.Input.DataPacking        = DFSDM_CHANNEL_STANDARD_MODE;

		//Each data pin carries 2 mics, one on the rising edge and one on the falling edge
		if(i % 2 == 0){
			//Rising edge mic reads its own channel's pin
			hChan[i].Init.Input.Pins           = DFSDM_CHANNEL_SAME_CHANNEL_PINS;
			hChan[i].Init.SerialInterface.Type = DFSDM_CHANNEL_SPI_RISING;
		} else {
			//Falling edge mic reads the next channel's pin
			hChan[i].Init.Input.Pins           = DFSDM_CHANNEL_FOLLOWING_CHANNEL_PINS;
			hChan[i].Init.SerialInterface.Type = DFSDM_CHANNEL_SPI_FALLING;
		}

		hChan[i].Init.SerialInterface.SpiClock = DFSDM_CHANNEL_SPI_CLOCK_INTERNAL;
		hChan[i].Init.Awd.FilterOrder          = DFSDM_CHANNEL_FASTSINC_ORDER;
		hChan[i].Init.Awd.Oversampling         = 1;		// watchdog unused, but must be 1..32
		hChan[i].Init.RightBitShift            = RIGHT_SHIFT;
		HAL_DFSDM_ChannelInit(&hChan[i]);

		//One filter software triggered start, other 3 synced to that one
		hFilt[i].Instance                         = fInst[i];
		if(i == 0)
			hFilt[i].Init.RegularParam.Trigger    = DFSDM_FILTER_SW_TRIGGER;
		else
			hFilt[i].Init.RegularParam.Trigger    = DFSDM_FILTER_SYNC_TRIGGER;
		hFilt[i].Init.RegularParam.FastMode       = ENABLE;
		hFilt[i].Init.RegularParam.DmaMode        = ENABLE;
		hFilt[i].Init.FilterParam.SincOrder       = SINC_ORDER;
		hFilt[i].Init.FilterParam.Oversampling    = FOSR;
		hFilt[i].Init.FilterParam.IntOversampling = 1;
		HAL_DFSDM_FilterInit(&hFilt[i]);
		HAL_DFSDM_FilterConfigRegChannel(&hFilt[i], channel[i], DFSDM_CONTINUOUS_CONV_ON);
	}
}

// This function is what makes everything work
// Don't touch it...
// (Increments the system clock)
void SysTick_Handler(void) {
  HAL_IncTick();
}

// Mic DMA interrupts (one per mic)
void DMA2_Stream0_IRQHandler(void) { HAL_DMA_IRQHandler(&hDma[0]); }
void DMA2_Stream5_IRQHandler(void) { HAL_DMA_IRQHandler(&hDma[1]); }
void DMA2_Stream6_IRQHandler(void) { HAL_DMA_IRQHandler(&hDma[2]); }
void DMA2_Stream7_IRQHandler(void) { HAL_DMA_IRQHandler(&hDma[3]); }
