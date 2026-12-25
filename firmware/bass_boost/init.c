#include "init.h"
#include <stdio.h>
#include <stdbool.h>

/**
  * @brief  System Clock Configuration
  *         The system Clock is configured as follow :
  *            System Clock source            = PLL (HSE)
  *            SYSCLK(Hz)                     = 216000000
  *            HCLK(Hz)                       = 216000000
  *            AHB Prescaler                  = 1
  *            APB1 Prescaler                 = 4
  *            APB2 Prescaler                 = 2
  *            HSE Frequency(Hz)              = 8000000
  *            PLL_M                          = 8
  *            PLL_N                          = 432
  *            PLL_P                          = 2
  *            PLL_Q                          = 9
  *            PLL_R                          = 7
  *            VDD(V)                         = 3.3
  *            Main regulator output voltage  = Scale1 mode
  *            Flash Latency(WS)              = 7
  *
  * @param  None
  * @retval None
  */
void SystemClock_Config(void) {
  RCC_ClkInitTypeDef RCC_ClkInitStruct;
  RCC_OscInitTypeDef RCC_OscInitStruct;
  HAL_StatusTypeDef ret = HAL_OK;

  /* Enable HSE Oscillator and activate PLL with HSE as source */
  RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSE;
  RCC_OscInitStruct.HSEState = RCC_HSE_BYPASS;
  RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
  RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSE;
  RCC_OscInitStruct.PLL.PLLM = 8;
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
	Clock_Inits();

	/* UART configured as follows:
		- Word Length = 8 Bits
		- Stop Bit = No Stop bits
		- Parity = None
		- BaudRate = 115200 baud
		- Hardware flow control disabled (RTS and CTS signals)
	*/
	initUart(&USB_UART, 115200, USART3);

	setbuf(stdout, NULL); // Disable stdout line-buffered mode
}

// Initializes clocks for various peripherals. Some might need to be added!
void Clock_Inits(void) {
	// Clock all GPIO ports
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
	// Clock all Timers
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
	// Clock all UART+SPI
	__HAL_RCC_USART1_CLK_ENABLE();
	__HAL_RCC_USART2_CLK_ENABLE();
	__HAL_RCC_USART3_CLK_ENABLE();
	__HAL_RCC_UART4_CLK_ENABLE();
	__HAL_RCC_UART5_CLK_ENABLE();
	__HAL_RCC_USART6_CLK_ENABLE();
	__HAL_RCC_UART7_CLK_ENABLE();
	__HAL_RCC_UART8_CLK_ENABLE();
	__HAL_RCC_SPI1_CLK_ENABLE();
	__HAL_RCC_SPI2_CLK_ENABLE();
	__HAL_RCC_SPI3_CLK_ENABLE();
	__HAL_RCC_SPI4_CLK_ENABLE();
	__HAL_RCC_SPI5_CLK_ENABLE();
	__HAL_RCC_SPI6_CLK_ENABLE();
	// ADC and DAC
	__HAL_RCC_DAC_CLK_ENABLE();
	__HAL_RCC_ADC1_CLK_ENABLE();
	__HAL_RCC_ADC2_CLK_ENABLE();
	__HAL_RCC_ADC3_CLK_ENABLE();
	// DMA Clocks
	__HAL_RCC_DMA1_CLK_ENABLE();
	__HAL_RCC_DMA2_CLK_ENABLE();

	// RoomPrint: serial audio interface
	__HAL_RCC_SAI1_CLK_ENABLE();

}

// This function is what makes HAL_Delay() (and other things) work
// Don't touch it...
// (Increments the system clock)
void SysTick_Handler(void) {
  HAL_IncTick();
}

//ROOMPRINT Specific Init - all above comes from uProcSys template excluding line 151 to enable SAI clock
//----------------------------------------------------------------------------------------------

#define XSMT_PORT        GPIOF			//XSMT Mutes system if driven low
#define XSMT_PIN         GPIO_PIN_13	//reffered to as DAC mute

SAI_HandleTypeDef  hsaiA;     // SAI A: async master TX -> DAC
SAI_HandleTypeDef  hsaiB;     // SAI B: sync slave RX <- ADC
DMA_HandleTypeDef  hdmaTx;	  // DAC DMA Handler
DMA_HandleTypeDef  hdmaRx;	  // ADC DMA Handler
IWDG_HandleTypeDef hiwdg;	  // Watchdog Handler

static bool wdgReset = false; //Assume init is not caused by watchdog (check during init())

//Helpers
//Function control of DAC mute pin (mutes DAC)
void Mute(void) {
	HAL_GPIO_WritePin(XSMT_PORT, XSMT_PIN, GPIO_PIN_RESET);
}

//Function control of DAC mute pin (unmutes DAC)
void Unmute(void) {
	HAL_GPIO_WritePin(XSMT_PORT, XSMT_PIN, GPIO_PIN_SET);
}

//Watchdog reset flag getter for main
bool getWDGR(void){
	return wdgReset;
}

//If there's a fault mute system and try reset
void Fault(void) {
    Mute();
    HAL_Delay(500);
    NVIC_SystemReset();
}


//GPIO
//All that needs initializing here is a pin that drives the DAC mute, for now
static void GPIO_Init(void)
{
    GPIO_InitTypeDef g = {0};

    HAL_GPIO_WritePin(XSMT_PORT, XSMT_PIN, GPIO_PIN_RESET);
    g.Pin   = XSMT_PIN;
    g.Mode  = GPIO_MODE_OUTPUT_PP;
    g.Pull  = GPIO_NOPULL;			// external pulldown
    g.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(XSMT_PORT, &g);

}

// SAI Setup
static void SAIClock_Config(void)
{
    RCC_PeriphCLKInitTypeDef pclk = {0};
    HAL_RCCEx_GetPeriphCLKConfig(&pclk);

    pclk.PeriphClockSelection = RCC_PERIPHCLK_SAI1;			//SAI clock initialized in clock inits
    pclk.Sai1ClockSelection   = RCC_SAI1CLKSOURCE_PLLSAI;	//PLL phase locked loop is a circuit that builds a faster clock in reference to a slower clock
    pclk.PLLSAI.PLLSAIN       = 344;						//344MHz
    pclk.PLLSAI.PLLSAIQ       = 7;							//344/7 ~ 49MHz
    pclk.PLLSAI.PLLSAIP       = RCC_PLLSAIP_DIV8;			//unused - needs valid value
    pclk.PLLSAI.PLLSAIR       = 7;                  		//unused - needs valid value
    pclk.PLLSAIDivQ           = 1;							//keep full 49MHz

    if (HAL_RCCEx_PeriphCLKConfig(&pclk) != HAL_OK)
    	Fault();
}

// SAI Block config, sets clocks and other signals
static void SAI_Init(void)
{
    //Block A is transmitter to DAC, generator of clock signals and fs for both chips
    hsaiA.Instance            = SAI1_Block_A;
    hsaiA.Init.AudioMode      = SAI_MODEMASTER_TX;			//Master of another SAI block
    hsaiA.Init.Synchro        = SAI_ASYNCHRONOUS;			//Generates its own clocks
    hsaiA.Init.SynchroExt     = SAI_SYNCEXT_DISABLE;		//Async from SAI2
    hsaiA.Init.OutputDrive    = SAI_OUTPUTDRIVE_ENABLE;		//Immediately Drive SD line so DAC DIN doesn't float
    hsaiA.Init.NoDivider      = SAI_MASTERDIVIDER_ENABLE;   //calculate MCLK divider from target frequency divider
    hsaiA.Init.FIFOThreshold  = SAI_FIFOTHRESHOLD_1QF;		//Quarter full buffers for more frequent transfers
    hsaiA.Init.AudioFrequency = SAI_AUDIO_FREQUENCY_48K;	//Calculates divider for this target frequency
    hsaiA.Init.MonoStereoMode = SAI_STEREOMODE;				//Mode that splits L and R (rather than Mono)
    hsaiA.Init.CompandingMode = SAI_NOCOMPANDING;			//No compression (useful for phones not here)
    hsaiA.Init.TriState       = SAI_OUTPUT_NOTRELEASED;		//Always drive SDA line

    //Catch Startup Failure
    if (HAL_SAI_InitProtocol(&hsaiA, SAI_I2S_STANDARD, SAI_PROTOCOL_DATASIZE_32BIT, 2)!= HAL_OK)
    	Fault();

    //Block B is sync slave receiver from ADC, uses A's signals internally
    hsaiB.Instance            = SAI1_Block_B;
    hsaiB.Init.AudioMode      = SAI_MODESLAVE_RX;			//Slave to another SAI block
    hsaiB.Init.Synchro        = SAI_SYNCHRONOUS;			//Synced to SAI1's other block (block A)
    hsaiB.Init.SynchroExt     = SAI_SYNCEXT_DISABLE;		//Async from SAI2
    hsaiB.Init.OutputDrive    = SAI_OUTPUTDRIVE_DISABLE;	//No effect for sync slave
    hsaiB.Init.NoDivider      = SAI_MASTERDIVIDER_ENABLE;	//No effect for sync slave
    hsaiB.Init.FIFOThreshold  = SAI_FIFOTHRESHOLD_1QF;		//Quarter full buffers as above
    hsaiB.Init.AudioFrequency = SAI_AUDIO_FREQUENCY_48K;	//No effect for sync slave
    hsaiB.Init.MonoStereoMode = SAI_STEREOMODE;				//Split L and R
    hsaiB.Init.CompandingMode = SAI_NOCOMPANDING;			//No compression
    hsaiB.Init.TriState       = SAI_OUTPUT_NOTRELEASED;		//No effect for RX SAI

    //Catch startup failure
    if (HAL_SAI_InitProtocol(&hsaiB, SAI_I2S_STANDARD, SAI_PROTOCOL_DATASIZE_32BIT, 2)!= HAL_OK)
    	Fault();
}

//DMA:
//Both streams need to have increment, data size,
//buffer, fifo, and burst size set as such, remaining
// config done below in SAI Msp for each block
void DMA_Common(DMA_HandleTypeDef *h)
{
    h->Init.PeriphInc           = DMA_PINC_DISABLE;			//SAI data reg is overwritten, address unchanged
    h->Init.MemInc              = DMA_MINC_ENABLE;			//Increment in DMA buffer
    h->Init.PeriphDataAlignment = DMA_PDATAALIGN_WORD;		//32 bit transfer size,
    h->Init.MemDataAlignment    = DMA_MDATAALIGN_WORD;		//per SAIs 24 bit data format
    h->Init.Mode                = DMA_CIRCULAR;				//buffer cyclical enables half buffer transfers
    h->Init.FIFOMode            = DMA_FIFOMODE_ENABLE;		//fifo required to keep audio frames ordered
    h->Init.FIFOThreshold       = DMA_FIFO_THRESHOLD_FULL;	//and stops any overwriting
    h->Init.MemBurst            = DMA_MBURST_SINGLE;		//one word per transfer request,
    h->Init.PeriphBurst         = DMA_PBURST_SINGLE;		//no burst transfers
}


//GPIO and DMA config, also establishes SAI error interrupt
void HAL_SAI_MspInit(SAI_HandleTypeDef *hsai)
{
	//Common to all, alternate (AF6 -> SAI1), no pull, very high speed,
    GPIO_InitTypeDef g = {0};
    g.Mode      = GPIO_MODE_AF_PP;
    g.Pull      = GPIO_NOPULL;
    g.Speed     = GPIO_SPEED_FREQ_VERY_HIGH;
    g.Alternate = GPIO_AF6_SAI1;

    if (hsai->Instance == SAI1_Block_A) {
    	//Master Clock, Bit Clock, SDA
        g.Pin = GPIO_PIN_2 | GPIO_PIN_5 | GPIO_PIN_6;
        HAL_GPIO_Init(GPIOE, &g);

        //L/R clock (fs)
        g.Pin =  GPIO_PIN_4;
        g.Speed = GPIO_SPEED_MEDIUM;					//softer edges to tame ringing that mis-framed conversions
        HAL_GPIO_Init(GPIOE, &g);

        hdmaTx.Instance       = DMA2_Stream1;
        hdmaTx.Init.Channel   = DMA_CHANNEL_0;
        hdmaTx.Init.Direction = DMA_MEMORY_TO_PERIPH;
        hdmaTx.Init.Priority  = DMA_PRIORITY_HIGH;		//Not as high priority, input most important to avoid data loss
        DMA_Common(&hdmaTx);

        //Catch startup failure
        if (HAL_DMA_Init(&hdmaTx) != HAL_OK)
        	Fault();

        //Peripheral linking
        __HAL_LINKDMA(hsai, hdmatx, hdmaTx);

        //Prio = 1 to yield to DAC IRQ
        HAL_NVIC_SetPriority(DMA2_Stream1_IRQn, 1, 0);
        HAL_NVIC_EnableIRQ(DMA2_Stream1_IRQn);
    }
    else if (hsai->Instance == SAI1_Block_B) {
    	//Just SDB, other signals passed internally
        g.Pin = GPIO_PIN_3;
        HAL_GPIO_Init(GPIOE, &g);

        hdmaRx.Instance       = DMA2_Stream4;
        hdmaRx.Init.Channel   = DMA_CHANNEL_1;
        hdmaRx.Init.Direction = DMA_PERIPH_TO_MEMORY;
        hdmaRx.Init.Priority  = DMA_PRIORITY_VERY_HIGH;		//Need to always be taking samples
        DMA_Common(&hdmaRx);

        //Catch startup failure
        if (HAL_DMA_Init(&hdmaRx) != HAL_OK)
        	Fault();

        //Peripheral linking
        __HAL_LINKDMA(hsai, hdmarx, hdmaRx);

        //Highest priority interrupt
        HAL_NVIC_SetPriority(DMA2_Stream4_IRQn, 0, 0);
        HAL_NVIC_EnableIRQ(DMA2_Stream4_IRQn);
    }

    HAL_NVIC_SetPriority(SAI1_IRQn, 1, 0);	//SAI Error IRQ
    HAL_NVIC_EnableIRQ(SAI1_IRQn);
}

//IRQs
//Simple HAL type IRQ handling for DMA streams
//SAI Handler combines A and B into single IRQ
void DMA2_Stream1_IRQHandler(void) { HAL_DMA_IRQHandler(&hdmaTx); }
void DMA2_Stream4_IRQHandler(void) { HAL_DMA_IRQHandler(&hdmaRx); }
void SAI1_IRQHandler(void) { HAL_SAI_IRQHandler(&hsaiA); HAL_SAI_IRQHandler(&hsaiB); }

//Watchdog
//Freezes watchdog in debug mode
//Configures count to ~1ms, wait to ~250ms
void Watchdog_Init(void)
{
    __HAL_DBGMCU_FREEZE_IWDG();					//Freeze in debug (allows breakpoints to not trigger IDWG reset)
    hiwdg.Instance       = IWDG;				//Only watchdog is IDWG independent watchdog
    hiwdg.Init.Prescaler = IWDG_PRESCALER_32;	//1kHz clock ~ 1ms
    hiwdg.Init.Window    = IWDG_WINDOW_DISABLE;	//Window mode also resets if feed is too early, don't care about running too fast
    hiwdg.Init.Reload    = 250;					//250ms wait to call watchdog reset

    //Catch startup failure
    if (HAL_IWDG_Init(&hiwdg) != HAL_OK)
    	Fault();
}

//Resets watchdog countdown
void feedDog(void) {
	HAL_IWDG_Refresh(&hiwdg);
}

//Call all inits with DAC muted, SAI must go last
void RP_Init(void){
    GPIO_Init();
    Mute();

    //Determine if init called by watchdog resetting chip (as opposed to normal bring up)
    wdgReset = (__HAL_RCC_GET_FLAG(RCC_FLAG_IWDGRST) != 0);
    //Clear flags (otherwise all inits would show watchdog reset
    __HAL_RCC_CLEAR_RESET_FLAGS();

    SAIClock_Config();
    SAI_Init();
}
