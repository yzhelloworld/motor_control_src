/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.c
  * @brief          : Main program body
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2026 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
  ******************************************************************************
  */
/* USER CODE END Header */
/* Includes ------------------------------------------------------------------*/
#include "main.h"
#include "adc.h"
#include "comp.h"
#include "dac.h"
#include "dma.h"
#include "fdcan.h"
#include "opamp.h"
#include "tim.h"
#include "usart.h"
#include "gpio.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include <stdio.h>
#include "math_utils.h"    /* 角度/限幅/符号/一阶低通等纯数学工具 */
#include "hall_sensor.h"   /* Hall 扇区定位、测速与角度外推 */
#include "current_sense.h" /* 电流零点校准、电流/母线电压换算 */
#include "motor_driver.h"  /* TIM1 三相互补 PWM 封装 */
#include "speed_loop.h"    /* 1 kHz 转速环 PI */
#include "current_loop.h"  /* 10 kHz 电流环 + 启停/故障状态机 */
/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN PTD */

/* USER CODE END PTD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */
/* Hall 安装相位补偿：220° 电角度（与调试正常的 STM32G4_FOC_SpeedLoop_1 完全一致，更换电机/安装需重新标定） */
#define PHASE_SHIFT_ANGLE (float)(220.0f / 360.0f * 2.0f * FOC_PI)

/* TIM1 中心对齐：160 MHz / (2 × 8000) = 10 kHz（PWM 与 FOC 电流环频率） */
#define FOC_HZ 10000.0f
/* TIM4 计数时钟：160 MHz / 50 = 3.2 MHz */
#define HALL_TIM_HZ 3200000.0f
/* 电机极对数：2 对极（4 极） */
#define MOTOR_POLE_PAIRS 2.0f
/* 初始机械转速给定 (rpm)；旧模型要求不低于约 1000 rpm */
#define SPEED_REF_RPM 1000.0f
/* 电流换算系数：3.3 V / 4096 / (运放增益 × 5 mΩ 分流电阻) */
#define CURRENT_SENSE_K 0.02197265625f
/* 母线电压分压比：(R45 + R46) / R46 = (75 kΩ + 3 kΩ) / 3 kΩ */
#define VBUS_DIVIDER 26.0f
/* USER CODE END PD */

/* Private macro -------------------------------------------------------------*/
/* USER CODE BEGIN PM */

/* USER CODE END PM */

/* Private variables ---------------------------------------------------------*/

/* USER CODE BEGIN PV */
/* 实时采样与状态量 */
float Ia, Ib, Ic;
uint16_t adc1_in1, adc1_in2, adc1_in3;
float HallTemp = 0.0f;
float HallTheta = 0.0f;
float HallSpeed = 0.0f;
uint8_t HallReadTemp = 0;

/* 电机启停请求：0=停止，1=启动；Button3(PC13) 外部中断翻转 */
uint8_t Motor_state = 0;
float g_motor_on_off = 0.0f;
float g_speed_ref = SPEED_REF_RPM;

/* 调试镜像变量：volatile 全局量，便于 Live Watch / 监视窗口读取 */
volatile float g_dbg_v_bus = 0.0f;
volatile float g_dbg_ia = 0.0f;
volatile float g_dbg_ib = 0.0f;
volatile float g_dbg_ic = 0.0f;
volatile float g_dbg_theta = 0.0f;
volatile float g_dbg_speed = 0.0f;
volatile float g_dbg_id = 0.0f;
volatile float g_dbg_iq = 0.0f;
volatile float g_dbg_iq_ref = 0.0f;
volatile uint8_t g_dbg_cl_state = 0;

/* FOC 算法模块实例 */
hall_sensor_t g_hall;
current_sensor_t g_currsense;
speed_loop_t g_speed_loop;
current_loop_t g_curr_loop;
/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
void SystemClock_Config(void);
/* USER CODE BEGIN PFP */
static void foc_high_freq_task(void);
/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */

/* USER CODE END 0 */

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{

  /* USER CODE BEGIN 1 */

  /* USER CODE END 1 */

  /* MCU Configuration--------------------------------------------------------*/

  /* Reset of all peripherals, Initializes the Flash interface and the Systick. */
  HAL_Init();

  /* USER CODE BEGIN Init */

  /* USER CODE END Init */

  /* Configure the system clock */
  SystemClock_Config();

  /* USER CODE BEGIN SysInit */

  /* USER CODE END SysInit */

  /* Initialize all configured peripherals */
  MX_GPIO_Init();
  MX_DMA_Init();
  MX_USART3_UART_Init();
  MX_ADC1_Init();
  MX_ADC2_Init();
  MX_OPAMP1_Init();
  MX_OPAMP2_Init();
  MX_OPAMP3_Init();
  MX_TIM1_Init();
  MX_COMP1_Init();
  MX_DAC1_Init();
  MX_DAC3_Init();
  MX_FDCAN1_Init();
  MX_TIM4_Init();
  /* USER CODE BEGIN 2 */
  /* 1. 启动片内三路运放（三相电流调理） */
  HAL_OPAMP_Start(&hopamp1);
  HAL_OPAMP_Start(&hopamp2);
  HAL_OPAMP_Start(&hopamp3);

  /* 2. ADC 自校准并清除残留标志 */
  HAL_ADCEx_Calibration_Start(&hadc1, ADC_SINGLE_ENDED);
  HAL_ADCEx_Calibration_Start(&hadc2, ADC_SINGLE_ENDED);
  __HAL_ADC_CLEAR_FLAG(&hadc1, ADC_FLAG_JEOC);
  __HAL_ADC_CLEAR_FLAG(&hadc1, ADC_FLAG_EOC);
  __HAL_ADC_CLEAR_FLAG(&hadc2, ADC_FLAG_JEOC);

  /* 3. 启动 ADC 注入组：ADC1 开中断，ADC2 由 TIM1_CC4 同步触发 */
  HAL_ADCEx_InjectedStart_IT(&hadc1);
  HAL_ADCEx_InjectedStart(&hadc2);

  /* 4. TIM1：中心对齐 ARR=7999，CCR4=7998 产生 OC4REF 触发 ADC */
  TIM1->ARR = 8000 - 1;
  TIM1->CCR4 = 8000 - 2;
  HAL_TIM_Base_Start(&htim1);
  HAL_TIM_PWM_Start(&htim1, TIM_CHANNEL_4);

  /* 5. DAC 调试/比较器阈值：DAC3 固定 3000（约 2.4 V）给 COMP1 作过流阈值 */
  HAL_DAC_SetValue(&hdac3, DAC_CHANNEL_1, DAC_ALIGN_12B_R, 3000);
  HAL_DAC_Start(&hdac3, DAC_CHANNEL_1);
  HAL_DAC_Start(&hdac1, DAC_CHANNEL_1);

  /* 6. COMP1 硬件过流保护（输出接 TIM1 BRK） */
  HAL_COMP_Start(&hcomp1);

  /* 7. TIM4 Hall 传感器接口（捕获中断） */
  HAL_TIMEx_HallSensor_Start_IT(&htim4);

  /* 8. 初始化纯 C FOC 模块 */
  hall_sensor_init(&g_hall, PHASE_SHIFT_ANGLE, 0.3f, HALL_TIM_HZ, FOC_HZ, MOTOR_POLE_PAIRS);
  current_sensor_init(&g_currsense, CURRENT_SENSE_K);
  speed_loop_init(&g_speed_loop);
  current_loop_init(&g_curr_loop);
  g_speed_ref = SPEED_REF_RPM;

  /* 实时控制全部在中断内完成，主循环保留给后台任务 */
  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  while (1)
  {
    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */
  }
  /* USER CODE END 3 */
}

/**
  * @brief System Clock Configuration
  * @retval None
  */
void SystemClock_Config(void)
{
  RCC_OscInitTypeDef RCC_OscInitStruct = {0};
  RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};

  /** Configure the main internal regulator output voltage
  */
  HAL_PWREx_ControlVoltageScaling(PWR_REGULATOR_VOLTAGE_SCALE1_BOOST);

  /** Initializes the RCC Oscillators according to the specified parameters
  * in the RCC_OscInitTypeDef structure.
  */
  RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSE;
  RCC_OscInitStruct.HSEState = RCC_HSE_ON;
  RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
  RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSE;
  RCC_OscInitStruct.PLL.PLLM = RCC_PLLM_DIV3;
  RCC_OscInitStruct.PLL.PLLN = 40;
  RCC_OscInitStruct.PLL.PLLP = RCC_PLLP_DIV2;
  RCC_OscInitStruct.PLL.PLLQ = RCC_PLLQ_DIV2;
  RCC_OscInitStruct.PLL.PLLR = RCC_PLLR_DIV2;
  if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK)
  {
    Error_Handler();
  }

  /** Initializes the CPU, AHB and APB buses clocks
  */
  RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK|RCC_CLOCKTYPE_SYSCLK
                              |RCC_CLOCKTYPE_PCLK1|RCC_CLOCKTYPE_PCLK2;
  RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
  RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV1;
  RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV1;
  RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV1;

  if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_4) != HAL_OK)
  {
    Error_Handler();
  }
}

/* USER CODE BEGIN 4 */
/**
  * @brief  FOC 高频任务（10 kHz，ADC 注入完成中断中仅在 RUN 状态调用）
  *
  *   1. Hall 角度外推
  *   2. 读取三相电流 ADC 注入寄存器 JDR1/JDR2
  *   3. 电流换算 + 母线电压采样
  *   4. 电流环 FOC：Clark -> Park -> PI -> 反 Park -> SVPWM
  *   5. 更新 TIM1 三相比较值
  *   6. 刷新调试镜像量
  */
static void foc_high_freq_task(void)
{
  float v_bus;
  float tA, tB, tC;

  /* 1. 转子电角度外推 */
  HallTheta = hall_sensor_interpolate(&g_hall);

  /* 2. 读取三相电流注入结果：A=ADC1.JDR1，B=ADC2.JDR1，C=ADC1.JDR2 */
  adc1_in1 = hadc1.Instance->JDR1;
  adc1_in2 = hadc2.Instance->JDR1;
  adc1_in3 = hadc1.Instance->JDR2;

  /* 3. 电流换算 + 母线电压 */
  current_sensor_convert(&g_currsense, adc1_in1, adc1_in2, adc1_in3, &Ia, &Ib, &Ic);
  HAL_ADC_Start(&hadc2);
  v_bus = vbus_convert(HAL_ADC_GetValue(&hadc2), 3.3f, VBUS_DIVIDER);

  /* 4. 电流环 FOC */
  current_loop_run(&g_curr_loop, Ia, Ib, Ic, v_bus, HallTheta, g_speed_loop.iq_ref);

  /* 5. 写回 TIM1 CCR1/2/3 */
  current_loop_get_pwm(&g_curr_loop, &tA, &tB, &tC);
  motor_pwm_set_duty(&htim1, tA, tB, tC);

  /* 6. 调试镜像量 */
  g_dbg_v_bus = v_bus;
  g_dbg_ia = Ia;
  g_dbg_ib = Ib;
  g_dbg_ic = Ic;
  g_dbg_theta = HallTheta;
  g_dbg_id = g_curr_loop.id_meas;
  g_dbg_iq = g_curr_loop.iq_meas;
}

/**
  * @brief  中频任务（1 kHz，SysTick_Handler 调用）
  *         状态机推进 + RUN 状态下转速环 PI + 状态切换时的 PWM/校准动作。
  */
void medium_freq_task(void)
{
  static currloop_state_t prev_state = CL_STATE_IDLE;
  static int prev_start_cmd = 0;

  currloop_state_t curr_state;
  int start_cmd = (g_motor_on_off > 0.5f) ? 1 : 0;
  int stop_cmd = (g_motor_on_off < 0.5f && prev_start_cmd) ? 1 : 0;
  uint16_t fault_inject = CL_FAULT_NONE; /* 后续可接入软件故障源 */

  /* 1. 状态机 */
  current_loop_state_machine(&g_curr_loop, start_cmd, stop_cmd, fault_inject);
  curr_state = current_loop_get_state(&g_curr_loop);

  /* 2. 转速环 PI：仅 RUN 状态执行（1 kHz） */
  if (curr_state == CL_STATE_RUN)
  {
    speed_loop_run(&g_speed_loop, g_speed_ref, HallSpeed);
  }

  /* 调试镜像量 */
  g_dbg_speed = HallSpeed;
  g_dbg_iq_ref = g_speed_loop.iq_ref;
  g_dbg_cl_state = (uint8_t)curr_state;

  /* 3. 状态切换动作 */
  if (curr_state != prev_state)
  {
    switch (curr_state)
    {
    case CL_STATE_OFFSET_CALIB:
      /* 零矢量 50%：电机不输出电流，ADC 采样零点 */
      motor_pwm_set_duty(&htim1, CL_PWM_PERIOD * 0.5f, CL_PWM_PERIOD * 0.5f, CL_PWM_PERIOD * 0.5f);
      break;

    case CL_STATE_CHARGE_BOOT:
      /* 下桥臂导通给自举电容充电 */
      motor_pwm_lowside_on(&htim1);
      break;

    case CL_STATE_RUN:
    {
      uint16_t off_a, off_b, off_c;
      current_loop_get_calib(&g_curr_loop, &off_a, &off_b, &off_c);
      g_currsense.ia_offset = off_a;
      g_currsense.ib_offset = off_b;
      g_currsense.ic_offset = off_c;
      g_currsense.calibrated = 1;

      speed_loop_reset(&g_speed_loop);

      __disable_irq();
      g_hall.speed_prev = 0.0f;
      g_hall.speed = 0.0f;
      __enable_irq();

      motor_pwm_set_duty(&htim1, CL_PWM_PERIOD * 0.5f, CL_PWM_PERIOD * 0.5f, CL_PWM_PERIOD * 0.5f);
      break;
    }

    case CL_STATE_STOP:
      motor_pwm_stop(&htim1);
      break;

    case CL_STATE_FAULT_NOW:
    case CL_STATE_FAULT_OVER:
      motor_pwm_stop(&htim1);
      g_motor_on_off = 0.0f;
      Motor_state = 0;
      break;

    default:
      break;
    }
    prev_state = curr_state;
  }

  prev_start_cmd = start_cmd;
}

/**
  * @brief  Button3 (PC13) 上升沿回调：翻转启停请求
  */
void HAL_GPIO_EXTI_Callback(uint16_t GPIO_Pin)
{
  UNUSED(GPIO_Pin);
  if (Button3_Pin == GPIO_Pin)
  {
    Motor_state = (uint8_t)~Motor_state;
    if (Motor_state == 0)
    {
      g_motor_on_off = 0.0f;
    }
    else
    {
      g_motor_on_off = 1.0f;
    }
  }
}

/**
  * @brief  printf 重定向到 USART3（阻塞发送）
  */
int fputc(int ch, FILE *f)
{
  (void)f;
  while ((USART3->ISR & 0X40U) == 0U)
  {
  }
  USART3->TDR = (uint8_t)ch;
  return ch;
}

/**
  * @brief  ADC 注入转换完成回调（10 kHz）：FOC 高频任务调度入口
  */
void HAL_ADCEx_InjectedConvCpltCallback(ADC_HandleTypeDef *hadc)
{
  if (hadc != &hadc1)
  {
    return;
  }

  currloop_state_t state = current_loop_get_state(&g_curr_loop);
  adc1_in1 = hadc1.Instance->JDR1;
  adc1_in2 = hadc2.Instance->JDR1;
  adc1_in3 = hadc1.Instance->JDR2;

  switch (state)
  {
  case CL_STATE_OFFSET_CALIB:
    current_loop_calib_sample(&g_curr_loop, adc1_in1, adc1_in2, adc1_in3);
    break;

  case CL_STATE_RUN:
    foc_high_freq_task();
    break;

  case CL_STATE_CHARGE_BOOT:
    HallTheta = hall_sensor_interpolate(&g_hall);
    break;

  default:
    break;
  }
}

/**
  * @brief  TIM4 Hall 捕获回调：读取捕获值与三路 Hall 电平，更新角度和速度
  */
void HAL_TIM_IC_CaptureCallback(TIM_HandleTypeDef *htim)
{
  UNUSED(htim);
  if (htim == &htim4)
  {
    HallTemp = HAL_TIM_ReadCapturedValue(&htim4, TIM_CHANNEL_1);

    /* PB8=bit0(Hall1), PB7=bit1(Hall2), PB6=bit2(Hall3) */
    HallReadTemp = (uint8_t)HAL_GPIO_ReadPin(GPIOB, GPIO_PIN_8);
    HallReadTemp |= (uint8_t)(HAL_GPIO_ReadPin(GPIOB, GPIO_PIN_7) << 1);
    HallReadTemp |= (uint8_t)(HAL_GPIO_ReadPin(GPIOB, GPIO_PIN_6) << 2);

    hall_sensor_update(&g_hall, (uint32_t)HallTemp, HallReadTemp);

    HallTheta = g_hall.theta;
    HallSpeed = g_hall.speed / g_hall.pole_pairs;
  }
}
/* USER CODE END 4 */

/**
  * @brief  This function is executed in case of error occurrence.
  * @retval None
  */
void Error_Handler(void)
{
  /* USER CODE BEGIN Error_Handler_Debug */
  /* User can add his own implementation to report the HAL error return state */
  __disable_irq();
  while (1)
  {
  }
  /* USER CODE END Error_Handler_Debug */
}
#ifdef USE_FULL_ASSERT
/**
  * @brief  Reports the name of the source file and the source line number
  *         where the assert_param error has occurred.
  * @param  file: pointer to the source file name
  * @param  line: assert_param error line source number
  * @retval None
  */
void assert_failed(uint8_t *file, uint32_t line)
{
  /* USER CODE BEGIN 6 */
  /* User can add his own implementation to report the file name and line number,
     ex: printf("Wrong parameters value: file %s on line %d\r\n", file, line) */
  /* USER CODE END 6 */
}
#endif /* USE_FULL_ASSERT */
