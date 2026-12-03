"""Gorev 3b (BASLANGIC): /turtle1/pose mesajlarini CSV'ye yazan abone dugum.
Bu dosyayi ros2_ws/src/fishida_egitim/fishida_egitim/ icine kopyalayin."""
import rclpy
from rclpy.node import Node
from turtlesim.msg import Pose


class PozKaydedici(Node):

    def __init__(self):
        super().__init__('poz_kaydedici')
        self.declare_parameter('dosya', 'poz_kaydi.csv')
        ad = self.get_parameter('dosya').value
        self.f = open(ad, 'w')
        self.f.write('t_s,x,y,theta,v,w\n')
        self.t0 = None
        self.n = 0
        # TODO 1: /turtle1/pose topic'ine abone olun; her mesajda self.geldi cagrilsin.
        self.get_logger().info(f'Kayit dosyasi: {ad}')

    def geldi(self, msg):
        t = self.get_clock().now().nanoseconds * 1e-9
        if self.t0 is None:
            self.t0 = t
        # TODO 2: t - self.t0, msg.x, msg.y, msg.theta, msg.linear_velocity, msg.angular_velocity
        #         degerlerini virgulle ayirip bir satir olarak self.f'e yazin. self.n'i artirin.
        #         Her 100 satirda bir self.f.flush() yapin ve log yazin.

    def kapat(self):
        self.f.close()
        self.get_logger().info(f'Toplam {self.n} satir, dosya kapatildi')


def main(args=None):
    rclpy.init(args=args)
    node = PozKaydedici()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.kapat()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
